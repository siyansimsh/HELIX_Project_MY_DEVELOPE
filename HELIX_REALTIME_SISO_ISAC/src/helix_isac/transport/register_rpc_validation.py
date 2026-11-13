"""Owned compile/wait and localhost checks for the undeployed HRC1 candidate."""
import fcntl
from pathlib import Path
import shutil
import subprocess
import sys

from ..storage import PROJECT, REPO, load, checked, descriptor, atomic_json
from ..checkpoint import source_identity
from ..processes import process_identity, publish_terminal
from ..runner import admit, requested_stop


def run(root, *, entry, started_ns, standby=False):
    root = root.resolve()
    owner = admit(root, entry, started_ns=started_ns)
    if standby:
        owner.standby()
    commands, compile_inputs = [], []
    failure = binary = oracle = None
    stopped = False
    compiler = Path(shutil.which('gcc')).resolve()
    python = Path(sys.executable).resolve()
    tools = {compiler.name: descriptor(compiler), python.name: descriptor(python)}
    support = []

    def execute(name, argv):
        owner.check_stop()
        owner.progress(name)
        for pin in [*tools.values(), *support, *compile_inputs]:
            checked(pin)
        stage = root / name
        stage.mkdir()
        atomic_json(stage / 'COMMAND.json', dict(argv=argv, cwd=str(root)))
        with (stage / 'stdout').open('xb') as out, (stage / 'stderr').open('xb') as err:
            with (PROJECT / 'state/runtime/.operation.lock').open('a') as lock:
                fcntl.flock(lock, fcntl.LOCK_EX)
                owner.check_stop()
                child = subprocess.Popen(argv, cwd=root, stdout=out, stderr=err)
                record = dict(pid=child.pid, process_identity=process_identity(child.pid), root=str(stage),
                              kind='HOST_REGISTER_RPC_CHECK', hardware_accessed=False)
                registry = PROJECT / f'state/runtime/PROCESS_HRC_{child.pid}_{owner.epoch}.json'
                atomic_json(stage / 'PROCESS.json', record)
                atomic_json(registry, record)
            code = child.wait()
            publish_terminal(record, registry, returncode=code)
        commands.append(dict(name=name, command=descriptor(stage / 'COMMAND.json'),
            stdout=descriptor(stage / 'stdout'), stderr=descriptor(stage / 'stderr'), returncode=code,
            process=descriptor(stage / 'PROCESS.json'), terminal=descriptor(stage / 'PROCESS_TERMINAL.json')))
        for pin in [*tools.values(), *support, *compile_inputs]:
            checked(pin)
        if binary:
            checked(binary)
        if requested_stop(root, owner.epoch):
            raise InterruptedError('register RPC stop after bounded tool')
        if code:
            raise RuntimeError(name + ': rc ' + str(code) + '\n' + (stage / 'stderr').read_text()[-1800:])

    try:
        owner.archive(source_identity())
        for name in ['cc1', 'collect2', 'as', 'ld', 'libubsan.so']:
            path = subprocess.check_output([str(compiler), '-print-file-name=' + name] if name == 'libubsan.so'
                else [str(compiler), '-print-prog-name=' + name], text=True).strip()
            path = Path(shutil.which(path) if '/' not in path else path).resolve()
            support.append(descriptor(path))
        native = root / 'source_archive/src/helix_isac/transport/native'
        source = native / 'register_rpc_service.c'
        compile_inputs = [descriptor(source), descriptor(native / 'register_rpc_service.h')]
        library = root / 'register_rpc_service.so'
        execute('compile', [str(compiler), '-std=c11', '-O1', '-g', '-Wall', '-Wextra', '-Werror', '-Wconversion',
            '-fsanitize=undefined', '-fno-sanitize-recover=all', '-fPIC', '-shared', str(source), '-o', str(library)])
        binary = descriptor(library)
        driver = root / 'source_archive/tests/register_rpc_checks.py'
        script = root / 'CHECK.py'
        script.write_text('import sys\nfrom pathlib import Path\n'
            f"sys.path[:0] = [{str(root / 'source_archive/src')!r}, {str(root / 'source_archive/tests')!r}, {str(REPO)!r}]\n"
            'import runpy\n' + f'runpy.run_path({str(driver)!r}, run_name="__main__")\n')
        compile_inputs.extend([descriptor(driver), descriptor(script)])
        execute('localhost_checks', [str(python), str(script), str(library), str(root / 'observed')])
        oracle = descriptor(root / 'REGISTER_RPC_QA.json')
        if load(checked(oracle))['status'] != 'PASS':
            raise ValueError('register RPC QA failed')
    except BaseException as error:
        failure = f'{type(error).__name__}: {error}'
        stopped = isinstance(error, (InterruptedError, SystemExit)) and requested_stop(root, owner.epoch)
    finally:
        status = 'STOPPED_BY_REQUEST' if stopped else ('FAILED' if failure else 'PASS')
        atomic_json(root / 'REGISTER_RPC_RECEIPT.json', dict(schema='HELIX_REGISTER_RPC_RECEIPT_V1', status=status,
            failure=failure, source_archive=descriptor(root / 'SOURCE_ARCHIVE.json') if (root / 'SOURCE_ARCHIVE.json').exists() else None,
            commands=commands, tools=tools, compiler_support=support, compile_inputs=compile_inputs,
            binary=binary, oracle=oracle, owned_processes_after=owner.others(),
            hardware_accessed=False, rf_operations=0, deployment_operations=0, board_commands=0,
            physical_register_map_assigned=False, physical_transport_qualified=False,
            production_25ms_transport_qualified=False, firmware_integrated=False, p3_dcp_opened=False))
        owner.finish(status, failure)
        from ..cli import save_current
        save_current()
    if failure and not stopped:
        raise RuntimeError(failure)
