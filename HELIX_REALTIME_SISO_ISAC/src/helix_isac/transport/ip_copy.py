"""Copy an XCI into a new result directory and constrain both output fields."""
import json
from pathlib import Path
from ..storage import descriptor,atomic_json,checked


def isolated_xci(original,destination,root):
    original=Path(original).resolve(strict=True);destination=Path(destination).resolve();root=Path(root).resolve(strict=True)
    if not destination.is_relative_to(root) or destination.exists():raise ValueError('new XCI destination under result root required')
    pin=descriptor(original);data=json.loads(checked(pin).read_text(),strict=False);instance=data['ip_inst']
    before=dict(gen_directory=instance['gen_directory'],outputdir=instance['parameters']['runtime_parameters']['OUTPUTDIR'])
    instance['gen_directory']='.';instance['parameters']['runtime_parameters']['OUTPUTDIR']=[dict(value='.')]
    atomic_json(destination,data);preimage=destination.with_suffix('.preimage.json');atomic_json(preimage,data)
    return dict(original=pin,copy=descriptor(destination),preimage=descriptor(preimage),rewritten_output_fields=before,
                component_parameters=instance['parameters']['component_parameters'])


def verify_isolated_xci(binding,root):
    root=Path(root).resolve(strict=True);path=Path(binding['copy']['path']).resolve(strict=True)
    if not path.is_relative_to(root):raise ValueError('copied XCI escaped result root')
    instance=json.loads(path.read_text(),strict=False)['ip_inst']
    if instance['parameters']['component_parameters']!=binding['component_parameters']:raise ValueError('copied IP component parameters changed')
    values=[instance['gen_directory'],instance['parameters']['runtime_parameters']['OUTPUTDIR'][0]['value']]
    outputs=[(path.parent/value).resolve() for value in values]
    if any(not output.is_relative_to(root) for output in outputs):raise ValueError('Vivado IP output escaped result root')
    checked(binding['original']);checked(binding['preimage'])
    return dict(copy_after_tool=descriptor(path),resolved_output_directories=[str(output) for output in outputs],contained=True)
