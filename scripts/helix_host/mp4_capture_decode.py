"""Run the pinned MP4 Bridge through live capture and fresh decode only.

The sealed Bridge still performs authorization, acquisition, decoding, accounting,
and cleanup. This adapter replaces only its final inline assembly dispatch. A new
batch authorization must pin this adapter; saved batches cannot be reactivated.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from unittest.mock import patch

from . import mp4_bridge as bridge
from .common import load, put, require, sha


POSTPROCESS_PENDING = 'LIVE_TWO_CHUNK_DECODE_PASS_POSTPROCESS_PENDING'
DISPATCH = 'DEFER_TO_SEPARATE_HOST_POSTPROCESS'


def _source_path() -> Path:
    return Path(__file__).resolve()


def authorization_template(batch_id: str, output: Path) -> Path:
    """Extend the existing inactive template with this dispatch identity."""
    output = Path(output).resolve()
    path = bridge.authorization_template(batch_id, output)
    value = load(path)
    value.update(postprocess_dispatch=DISPATCH,
                 capture_decode_adapter_sha256=sha(_source_path()))
    # The file was just created by the pinned template; no existing authority is changed.
    path.write_text(json.dumps(value, indent=2) + '\n')
    return path


def check_authorization(authorization: Path, batch_id: str):
    authority, context = bridge.check_authorization(Path(authorization).resolve(), batch_id)
    require(authority.get('postprocess_dispatch') == DISPATCH and
            authority.get('capture_decode_adapter_sha256') == sha(_source_path()),
            'LIVE_DISPATCH_IDENTITY', 'new batch must authorize the pinned capture/decode-only adapter')
    return authority, context


def _defer_assembly(_output, completed, *, live=False):
    require(live and len(completed) == 2 and
            {item['source']['index'] for item in completed} == {0, 1} and
            all(item['receipt']['status'] == 'DECODED_CHUNK_PASS' for item in completed),
            'POSTPROCESS_DISPATCH', 'two validated live chunks are required')
    return None


def _record_batch_result(path, value):
    if Path(path).name == 'BATCH_RESULT.json' and value.get('status') == 'LIVE_TWO_CHUNK_FILE_SHA_PASS_ONCE':
        require(value.get('completed_chunks') == 2 and value.get('error') is None,
                'POSTPROCESS_DISPATCH', 'unexpected successful batch state')
        value = dict(value, status=POSTPROCESS_PENDING,
                     postprocess_status='PENDING_SEPARATE_HOST_STEP',
                     board_lock='held across both chunks and fresh decode; released when this scope exits')
    return put(path, value)


def execute_live(authorization: Path, batch_id: str, *, preflight_only=False):
    authorization = Path(authorization).resolve()
    check_authorization(authorization, batch_id)
    if preflight_only:
        return bridge.execute_live(authorization, batch_id, preflight_only=True)
    # The original execute_live body and all child runners stay pinned and unchanged.
    # These two scoped substitutions are the whole post-decode dispatch change.
    with patch.object(bridge, 'assemble_received', _defer_assembly), \
         patch.object(bridge, 'put', _record_batch_result):
        root = bridge.execute_live(authorization, batch_id)
    result = load(Path(root) / 'BATCH_RESULT.json')
    require(result.get('status') == POSTPROCESS_PENDING,
            'POSTPROCESS_DISPATCH', 'batch did not stop after fresh decode')
    return root


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=('template', 'check', 'preflight', 'execute'))
    parser.add_argument('--batch-id', required=True)
    parser.add_argument('--authorization', type=Path, required=True)
    args = parser.parse_args(argv)
    if args.mode == 'template':
        path = authorization_template(args.batch_id, args.authorization)
    elif args.mode == 'check':
        check_authorization(args.authorization, args.batch_id)
        print('CAPTURE_DECODE_AUTHORIZATION_PASS_NO_BOARD_COMMANDS')
        return 0
    else:
        path = execute_live(args.authorization, args.batch_id,
                            preflight_only=args.mode == 'preflight')
    print(path)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
