#!/usr/bin/env python3
"""Read one explicit QPSK batch; play only its verified reconstructed MP4.

No RF/control sockets, acquisition subprocesses, or cross-batch discovery.
Progress advances only when the existing receiver publishes result receipts.
"""
import argparse
import datetime as dt
import hashlib
import json
from pathlib import Path
import sys
import threading

REPO = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
sys.path.insert(0, str(REPO / 'scripts'))


def read(path):
    return json.loads(Path(path).read_text())


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def check_descriptor(item, base=None):
    path = Path(item['path'])
    if not path.is_absolute():
        require(base is not None, '相對檔案路徑缺少基準')
        path = base / path
    require(path.is_file() and path.stat().st_size == item['size_bytes'] and
            digest(path) == item['sha256'], '檔案身分或內容不符：' + str(path))
    return path.resolve()


def check_claims(result, context):
    require(result['batch_id'] == context['batch_id'], '批次身分不符')
    require(result['status'] == 'FULL_FILE_SHA_PASS_ONCE' and not result.get('error'),
            '本批尚未完整通過驗證')
    expected = context['chunks']
    ids = [x['wire_index'] for x in expected]
    require(1 <= len(ids) <= 256 and ids == list(range(len(ids))), '區塊清單須完整、依序且在展示上限內')
    require(result['attempted_chunks'] == len(ids) and not result['not_started'], '接收塊數不足')
    captured = result['chunks']
    decoded = result['decode']['chunks']
    require([x['wire_index'] for x in captured] == ids and
            sorted(x['wire_index'] for x in decoded) == ids, '缺少或重複的接收／解碼區塊')
    for ref, got in zip(expected, captured):
        require(got['attempt_id'] == ref['attempt_id'] and
                got['classification'] == 'RX72_CAPTURE_CONTRACT_PASS', '接收區塊未通過')
        t = got['transport']
        require(t['complete'] is True and t['bytes'] == 97440 and
                t['datagrams'] == 12 and t['pcap_equals_raw'] is True, '接收資料不完整')
        dec = next(x for x in decoded if x['wire_index'] == ref['wire_index'])
        require(dec['status'] == 'PASS' and dec['tb_crc_pass'] is True and
                dec['cb_crc_errors'] == [0, 0, 0] and dec['target_identity_pass'] is True and
                dec['decoded_tb_sha256'] == dec['expected_tb_sha256'] == ref['reference']['sha256'],
                'CRC 或區塊內容身分未通過')


def verified_media(root, result, context):
    from helix_host import application
    check_claims(result, context)
    require(context['batch_id'] == root.name, '指定資料夾與批次不符')
    require(check_descriptor(result['run_context']) == root / 'RUN_CONTEXT.json', '批次脈絡不符')
    auth = read(check_descriptor(context['batch_authorization']))
    require(auth['batch_id'] == root.name and auth['live_execution_authorized'] is True and
            not any(auth.get(k) for k in ('test_fixture', 'offline_fixture', 'mock_only')),
            '不是這一批實際接收資料')
    setup = read(check_descriptor(auth['physical_setup']))
    require(setup['mode'] == 'OTA', '本展示入口限定 OTA 設定')
    for row in result['chunks']:
        capture = read(check_descriptor(row['result']))
        require(capture['run_id'] == row['attempt_id'] and
                capture['session_id'] == auth['session_id'] and
                capture['eligible_for_live_result'] is True and capture['offline'] is False,
                '接收來源身分不符')
    manifest_path = check_descriptor(result['decode']['archive'])
    require(manifest_path == root / 'decoded_batch/manifest.json', '解碼資料夾不屬於本批')
    manifest = read(manifest_path)
    require(manifest['provenance_kind'] == 'NEW_LIVE_CAPTURE' and manifest['dry_run'] is False and
            manifest['hardware_accessed'] is True and manifest['phy']['modulation'] == 'QPSK',
            '本入口需要實際 QPSK 接收資料')
    require(manifest['phy']['bandwidth_mode'] == 'BW_MODE_LOW' and
            manifest['rf']['center_frequency_mhz'] == 4900, '本展示入口限定 4.900 GHz / BW_LOW')
    pinned_receipt = check_descriptor(result['decode']['assembly'])
    check_descriptor(result['decode']['summary'])
    receipt_path, receipt, media = application.verify(manifest_path.parent)
    require(receipt_path.resolve() == pinned_receipt, '影片驗證收據與本批不符')
    require(media.resolve().is_relative_to(root / 'decoded_batch/application') and
            media.suffix == '.mp4' and receipt['unique_chunks'] == len(context['chunks']) and
            receipt['media_validation']['status'] == 'PASS', '重組影片尚未驗證')
    return dict(path=str(media), sha256=digest(media), size_bytes=media.stat().st_size,
                metadata=receipt['media_validation'].get('metadata', {}))


def snapshot(root):
    context_path = root / 'RUN_CONTEXT.json'
    if not context_path.exists():
        return dict(stage='等待本批開始', rows=[], received=0, total=0, complete=False)
    context = read(context_path)
    rows = []
    for c in context['chunks']:
        p = Path(c['capture_root']) / 'RUN_RESULT.json'
        row = dict(index=c['wire_index'], received=False, text='等待接收', crc='待解碼')
        if p.exists():
            r = read(p)
            require(r['run_id'] == c['attempt_id'], '接收結果屬於其他批次')
            t = r.get('transport', {})
            row['received'] = r['classification'] == 'RX72_CAPTURE_CONTRACT_PASS'
            row['text'] = (f"{t.get('bytes', 0):,} bytes / {t.get('datagrams', 0)} 包"
                           if row['received'] else str(r.get('reason') or r['classification']))
        rows.append(row)
    result_path = root / 'BATCH_RESULT.json'
    state = dict(stage='接收進行中', rows=rows, received=sum(x['received'] for x in rows), total=len(rows), complete=False)
    if state['received'] == len(rows):
        state['stage'] = '已收齊，等待 CRC 與檔案驗證'
    if result_path.exists():
        result = read(result_path)
        state['complete'] = True
        for d in (result.get('decode') or {}).get('chunks', []):
            row = next((x for x in rows if x['index'] == d['wire_index']), None)
            if row is not None:
                passed = d['status'] == 'PASS' and d['tb_crc_pass'] is True and d['cb_crc_errors'] == [0, 0, 0]
                row['crc'] = 'CB 3/3 · TB PASS' if passed else 'CRC／內容失敗'
        if result['status'] != 'FULL_FILE_SHA_PASS_ONCE':
            state.update(stage='本批未完整通過', error=result.get('error') or result['status'])
        else:
            state.update(stage='檔案驗證通過', media=verified_media(root, result, context))
    return state


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--batch', type=Path, required=True)
    parser.add_argument('--receipt-dir', type=Path)
    parser.add_argument('--autoplay', action='store_true')
    parser.add_argument('--check', action='store_true', help='Validate saved evidence only; no window or playback')
    args = parser.parse_args()
    root = args.batch.resolve()
    if args.check:
        state = snapshot(root)
        print(json.dumps(state, ensure_ascii=False, indent=2))
        if not state.get('media'):
            raise SystemExit(2)
        return
    require(args.receipt_dir is not None, '--receipt-dir required')
    logs = args.receipt_dir.resolve()
    logs.mkdir(parents=True, exist_ok=False)
    events = (logs / 'PLAYBACK_EVENTS.jsonl').open('x', buffering=1)

    def event(kind, **details):
        events.write(json.dumps(dict(event=kind, utc=dt.datetime.now(dt.timezone.utc).isoformat(),
            batch_id=root.name, new_rf_tx=0, **details), ensure_ascii=False) + '\n')

    import gi
    gi.require_version('Gtk', '3.0')
    gi.require_version('Gst', '1.0')
    gi.require_version('GstVideo', '1.0')
    gi.require_version('GdkX11', '3.0')
    from gi.repository import Gtk, Gst, GstVideo, Gdk, GdkX11, GLib
    Gst.init(None)

    class Demo(Gtk.Window):
        def __init__(self):
            super().__init__(title='HELIX｜無線影片檔案傳輸')
            self.set_default_size(1120, 690)
            self.set_position(Gtk.WindowPosition.CENTER)
            self.media = None
            self.busy = self.finished = self.auto_started = False
            self.started_from_saved = (root / 'BATCH_RESULT.json').exists()
            css = Gtk.CssProvider()
            css.load_from_data(b'''
                window { background: #101923; color: #edf4f8; }
                label { color: #edf4f8; font-family: "Noto Sans CJK TC", sans-serif; font-size: 15px; }
                .title { font-size: 28px; font-weight: bold; }
                .muted { color: #a6bacb; font-size: 13px; }
                .success { color: #57d9af; font-size: 23px; font-weight: bold; }
                .card { background: #1b2937; border-radius: 12px; padding: 20px; }
                button { background: #246852; color: white; border: 0; padding: 10px 18px; }
                button:disabled { background: #34414c; color: #9babb8; }
                progressbar trough { background: #304353; min-height: 12px; }
                progressbar progress { background: #57d9af; min-height: 12px; }
                progressbar text { color: #edf4f8; }
            ''')
            Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
            outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=16)
            outer.set_border_width(28)
            self.add(outer)

            def label(text, style=None):
                w = Gtk.Label(label=text, xalign=0)
                w.set_line_wrap(True)
                if style:
                    w.get_style_context().add_class(style)
                return w

            outer.pack_start(label('HELIX｜無線影片檔案傳輸', 'title'), False, False, 0)
            outer.pack_start(label('QPSK  ·  BW_LOW  ·  4.900 GHz  ·  OTA', 'muted'), False, False, 0)
            mode = '本批已完成：顯示已保存的實際接收結果' if self.started_from_saved else '監看本批接收記錄：每塊完成後更新'
            outer.pack_start(label(mode, 'muted'), False, False, 0)
            self.status = label('讀取與核對本批資料…', 'success')
            outer.pack_start(self.status, False, False, 0)
            middle = Gtk.Box(spacing=20)
            outer.pack_start(middle, True, True, 0)
            left = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=18)
            left.get_style_context().add_class('card')
            left.set_size_request(410, -1)
            middle.pack_start(left, False, False, 0)
            left.pack_start(label('接收與內容驗證'), False, False, 0)
            self.progress = Gtk.ProgressBar(show_text=True)
            left.pack_start(self.progress, False, False, 0)
            self.chunk_labels = []
            scroll = Gtk.ScrolledWindow()
            scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
            scroll.set_min_content_height(190)
            self.chunk_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
            scroll.add(self.chunk_box)
            left.pack_start(scroll, True, True, 0)
            self.file_label = label('檔案 SHA-256：待驗證', 'muted')
            left.pack_start(self.file_label, False, False, 0)
            right = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
            middle.pack_start(right, True, True, 0)
            right.pack_start(label('接收端影片'), False, False, 0)
            self.canvas = Gtk.DrawingArea()
            self.canvas.set_size_request(520, 300)
            self.canvas.set_double_buffered(False)
            right.pack_start(self.canvas, True, True, 0)
            self.play_status = label('完整接收與驗證通過後，自動播放一次。', 'muted')
            right.pack_start(self.play_status, False, False, 0)
            self.button = Gtk.Button(label='播放已接收影片')
            self.button.set_sensitive(False)
            self.button.connect('clicked', lambda _: self.play())
            right.pack_start(self.button, False, False, 0)
            outer.pack_start(label('完整接收 → CRC／SHA-256 驗證 → 播放；目前為檔案傳輸展示，非即時串流。', 'muted'), False, False, 0)
            outer.pack_start(label('批次：' + root.name, 'muted'), False, False, 0)
            self.player = Gst.ElementFactory.make('playbin')
            self.sink = Gst.ElementFactory.make('ximagesink')
            require(self.player is not None and self.sink is not None, 'GStreamer 播放元件不可用')
            self.sink.set_property('force-aspect-ratio', True)
            self.player.set_property('video-sink', self.sink)
            self.player.set_property('volume', 0.35)
            bus = self.player.get_bus()
            bus.add_signal_watch()
            bus.connect('message', self.message)
            bus.enable_sync_message_emission()
            bus.connect('sync-message::element', self.bind_video_window)
            self.connect('delete-event', self.before_close)
            self.connect('destroy', self.close)
            self.show_all()
            self.video_window_id = self.canvas.get_window().get_xid()
            GstVideo.VideoOverlay.set_window_handle(self.sink, self.video_window_id)
            event('APP_STARTED', source_mode='SAVED_COMPLETED_BATCH' if self.started_from_saved else 'WATCH_CURRENT_BATCH', autoplay=args.autoplay)
            GLib.timeout_add(500, self.poll)

        def poll(self):
            if self.finished:
                return False
            if not self.busy:
                self.busy = True
                def work():
                    try:
                        state = snapshot(root)
                    except json.JSONDecodeError:
                        state = dict(stage='等待接收記錄寫入完成', rows=[], received=0, total=0, complete=False)
                    except Exception as exc:
                        state = dict(stage='驗證未通過', error=str(exc), rows=[], received=0, complete=True)
                    GLib.idle_add(self.update, state)
                threading.Thread(target=work, daemon=True).start()
            return True

        def update(self, state):
            self.busy = False
            self.finished = state['complete']
            self.status.set_text(state['stage'])
            total=state.get('total',len(state['rows']))
            self.progress.set_fraction(state['received']/total if total else 0)
            self.progress.set_text(f"已收到 {state['received']} / {total} 塊" if total else '等待本批接收開始')
            while len(self.chunk_labels)<total:
                w=Gtk.Label(xalign=0)
                w.set_line_wrap(True)
                self.chunk_box.pack_start(w,False,False,0)
                w.show()
                self.chunk_labels.append(w)
            for row in state['rows']:
                self.chunk_labels[row['index']].set_text(f"C{row['index']}  {row['text']}\nCRC：{row['crc']}")
            if state.get('error'):
                self.play_status.set_text('未播放：' + state['error'])
                event('VALIDATION_FAILED', reason=state['error'])
            if state.get('media'):
                self.media = state['media']
                self.file_label.set_text(f"完整檔案：{self.media['size_bytes']:,} bytes\nSHA-256：一致\n{self.media['sha256'][:24]}…")
                self.button.set_sensitive(True)
                event('VALIDATED_RECEIVED_FILE', **self.media)
                if args.autoplay and not self.auto_started:
                    self.auto_started = True
                    self.play()
            return False

        def play(self):
            if not self.media:
                return
            try:
                require(digest(self.media['path']) == self.media['sha256'], '播放前檔案內容已變更')
                self.player.set_state(Gst.State.NULL)
                GstVideo.VideoOverlay.set_window_handle(self.sink, self.video_window_id)
                self.player.set_property('uri', Path(self.media['path']).as_uri())
                event('PLAY_REQUEST', path=self.media['path'], sha256=self.media['sha256'])
                require(self.player.set_state(Gst.State.PLAYING) != Gst.StateChangeReturn.FAILURE, '無法啟動播放器')
                self.play_status.set_text('正在播放本批接收到的影片…')
                self.button.set_sensitive(False)
            except Exception as exc:
                self.play_status.set_text(str(exc))
                event('PLAYBACK_ERROR', reason=str(exc))

        def bind_video_window(self, bus, message):
            structure = message.get_structure()
            if structure is not None and structure.get_name() == 'prepare-window-handle':
                # This signal runs on a streaming thread: use the cached XID, not GTK calls.
                GstVideo.VideoOverlay.set_window_handle(message.src, self.video_window_id)

        def message(self, bus, message):
            if message.type == Gst.MessageType.ERROR:
                error, debug = message.parse_error()
                self.player.set_state(Gst.State.NULL)
                self.play_status.set_text('播放失敗：' + str(error))
                self.button.set_sensitive(False)
                event('PLAYBACK_ERROR', reason=str(error), debug=debug)
            elif message.type == Gst.MessageType.STATE_CHANGED and message.src == self.player:
                _, new, _ = message.parse_state_changed()
                if new == Gst.State.PLAYING:
                    event('PLAYBACK_STARTED', path=self.media['path'], sha256=self.media['sha256'])
            elif message.type == Gst.MessageType.EOS:
                self.player.set_state(Gst.State.PAUSED)
                duration=self.media.get('metadata',{}).get('duration_seconds')
                self.play_status.set_text(f'播放完成 · {duration:.2f} 秒，可再次播放。' if duration else '播放完成，可再次播放。')
                self.button.set_label('再次播放已接收影片')
                self.button.set_sensitive(True)
                event('PLAYBACK_EOS', path=self.media['path'], sha256=self.media['sha256'], human_audio_video_confirmation='NOT_RECORDED')
                GLib.timeout_add(500, self.capture_window)

        def capture_window(self):
            path = logs / 'demo_window.png'
            if not path.exists():
                pixbuf = Gdk.pixbuf_get_from_window(self.get_window(), 0, 0, self.get_allocated_width(), self.get_allocated_height())
                if pixbuf:
                    pixbuf.savev(str(path), 'png', [], [])
            return False

        def close(self, *_):
            self.finished = True
            self.player.set_state(Gst.State.NULL)
            event('APP_CLOSED')
            Gtk.main_quit()

        def before_close(self, *_):
            self.finished = True
            self.player.set_state(Gst.State.NULL)
            return False

    Demo()
    Gtk.main()


if __name__ == '__main__':
    main()
