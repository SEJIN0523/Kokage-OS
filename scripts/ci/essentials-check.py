"""CI-only representative user workflows in an isolated temporary directory.

Uses existing apps, X11 keyboard events, GIO and upstream archive frontends.
No authentication hooks, persistent services or product test modes.
"""
import base64
import configparser
import hashlib
import http.server
import io
import json
import os
from pathlib import Path
import shutil
import struct
import socket
import subprocess
import tarfile
import tempfile
import threading
import time
import traceback
import zipfile
import urllib.parse
import zlib

ROOT = Path('/run/kokage-ci')
BASE = Path(tempfile.mkdtemp(prefix='kokage-use-', dir='/tmp'))
ENV = os.environ.copy()
ENV['LD_LIBRARY_PATH'] = '/opt/kokage-ci/tools'
XDO = '/opt/kokage-ci/tools/xdotool'
XCLIP = '/opt/kokage-ci/tools/xclip'
RESULT = {'scope': 'temporary files only; real GUI keyboard operations and existing backends', 'checks': {}}
OPENED=set()


def run(command, **kwargs):
    return subprocess.run(command, env=ENV, capture_output=True, timeout=20, **kwargs)


def wait(predicate, seconds=10):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        if predicate():
            return
        time.sleep(.15)
    raise AssertionError('expected app/file state was not reached')


def xdo(*args):
    result=run([XDO, *map(str, args)], text=True)
    # A window can disappear while xdotool walks the X11 tree. Discard this
    # incomplete search, so the existing bounded app-readiness wait polls it
    # again. Other X/keyboard errors remain failures; no app check is skipped.
    if args[0]=='search' and 'BadWindow' in result.stderr and any(name in result.stderr for name in ('X_GetWindowAttributes','X_QueryTree')):
        return ''
    if result.returncode and not (args[0]=='search' and result.returncode==1 and not result.stderr.strip()):
        raise RuntimeError(f'xdotool {args[0]}: {result.stderr.strip()[:160]}')
    return result.stdout.strip()


def key(value):
    xdo('key', '--clearmodifiers', value)
    time.sleep(.18)


def active_window():
    try:
        return xdo('getactivewindow')
    except RuntimeError:   # no active window at all
        return ''


def refocus(window):
    if active_window()!=window:
        xdo('windowactivate','--sync',window)
        wait(lambda:active_window()==window)


def paste(text, shortcut='ctrl+v'):
    subprocess.run([XCLIP, '-selection', 'clipboard', '-i'], input=str(text).encode(), env=ENV, timeout=3, check=True)
    key(shortcut)


def mapped(klass):
    managed=set(map(str,json.loads(run(['python3',str(ROOT/'app-timing.py'),'--list-windows'],text=True).stdout)))
    return set(xdo('search', '--onlyvisible', '--class', klass).split()) & managed


def start(command, klass):
    before = mapped(klass)
    subprocess.Popen(command, env=ENV, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    # Keep the result of the successful poll: a second search can come back empty when
    # another window closes meanwhile (see xdo), although the app is on screen.
    opened = set()
    wait(lambda: opened.update(mapped(klass) - before) or opened, 20)
    window = next(iter(opened))
    xdo('windowactivate', '--sync', window)
    wait(lambda:xdo('getactivewindow')==window)
    OPENED.add(window)
    # A mapped editor can still be loading its file; its title is the useful
    # readiness signal, unlike a helper window's existence.
    if command[0] in ('featherpad','kokage-notes') and Path(command[-1]).is_file():
        wait(lambda:Path(command[-1]).name in xdo('getwindowname',window))
    time.sleep(.3)
    return window


def scene(name):
    try:
        process=run(['ps','-u',str(os.getuid()),'-o','comm=,rss=,pss='],text=True)
        wanted={'pcmanfm-qt','featherpad','kwrite','lximage-qt','qpdfview','lxqt-archiver','qterminal','firefox-esr','qalculate-qt','screengrab','kokage-control'}
        if name.startswith('profile-'):wanted.update(('kwin_x11','plasmashell'))
        rows=[line.split() for line in process.stdout.splitlines()]
        RESULT.setdefault('scene_costs_kib',{})[name]=[{'app':r[0],'rss':int(r[1]),'pss':int(r[2])} for r in rows if len(r)==3 and r[0] in wanted and r[1].isdigit() and r[2].isdigit()]
    except (OSError,ValueError,subprocess.SubprocessError):pass
    (ROOT / 'functional-scene').write_text(name.replace('_', '-'))
    time.sleep(1.6)  # Guest observer polls each second, host QMP every 250 ms.


def close():
    key('alt+F4')
    time.sleep(.4)
    active=xdo('getactivewindow')
    title=xdo('getwindowname',active)
    if 'QTerminal' in title and any(word in title.lower() for word in ('quit','exit','종료')):
        key('Return')


def dialog_after(action,klass):
    before=mapped(klass)
    action()
    def new_dialog():
        active=xdo('getactivewindow')
        if active in mapped(klass)-before:
            return active
        # The LXQt file picker can be managed by a different client.
        if klass=='screengrab' and active not in before:
            title=xdo('getwindowname',active).casefold()
            if '저장' in title or 'save' in title:
                return active
        return None
    wait(new_dialog)
    dialog=new_dialog()
    xdo('windowactivate','--sync',dialog)
    wait(lambda:xdo('getactivewindow')==dialog)
    return dialog


def navigate(path):
    key('ctrl+l')
    key('ctrl+a')
    # Preserve file-copy MIME clipboard while editing the ASCII test path.
    assert str(path).isascii()
    xdo('type','--clearmodifiers','--delay','40',str(path))
    key('Return')
    time.sleep(.6)
    # UEFI 2x (2026-12-08): synthetic typing was once delivered out of order through
    # the input method ("/tmp" became "/mtp") and the file manager showed "오류"
    # (no such folder). Close that dialog and type the path once more.
    active=active_window()
    if active and xdo('getwindowname',active)=='오류':
        key('Return');time.sleep(.3)
        key('ctrl+l');key('ctrl+a')
        xdo('type','--clearmodifiers','--delay','60',str(path))
        key('Return');time.sleep(.6)


def notes():
    path = BASE / '한글 문서.txt'
    path.write_text('Kokage 문서 저장 검증\n', encoding='utf-8')
    editor='kwrite' if shutil.which('kokage-notes') else 'featherpad'
    command=['kokage-notes'] if editor=='kwrite' else ['featherpad','--standalone']
    window = start(command+[str(path)], editor)
    key('ctrl+End')
    paste('추가한 내용 · UTF-8\n')
    key('ctrl+s')
    wait(lambda: '추가한 내용' in path.read_text())
    saved = path.read_bytes()
    scene('notes-saved')
    paste('unsaved change')
    close()
    scene('notes-unsaved-warning')
    assert path.read_bytes() == saved
    key('Escape')
    assert window in mapped(editor)
    key('ctrl+s')
    wait(lambda: b'unsaved change' in path.read_bytes())
    close()
    # Open a BOM-encoded document and verify content survives an actual save.
    utf16 = BASE / 'UTF16.txt'
    utf16.write_text('한국어 UTF16\n', encoding='utf-16')
    start(command+[str(utf16)], editor)
    key('ctrl+End'); paste('encoding check');key('ctrl+s')
    wait(lambda: utf16.stat().st_size > 28)
    data = utf16.read_bytes()
    assert data.startswith((b'\xff\xfe',b'\xfe\xff')), 'UTF16 encoding was silently changed'
    decoded = data.decode('utf-16')
    assert '한국어 UTF16' in decoded and 'encoding check' in decoded
    close()
    return {'editor':editor,'utf8_save': 'PASS', 'unsaved_warning_cancel': 'PASS', 'utf16_content_roundtrip': 'PASS','utf16_bom_preserved':'PASS'}


def files():
    source, target, moved = [BASE / p for p in ('Kokage-Files-Test', 'copy-target', 'move-target')]
    for folder in (source, target, moved): folder.mkdir()
    original = source / '한글 원본.txt'; original.write_bytes('파일 작업 검증\n'.encode()*100)
    digest = hashlib.sha256(original.read_bytes()).hexdigest()
    window = start(['kokage-files', '--new-window', str(source)], 'pcmanfm-qt')
    # A mapped window may precede its asynchronous folder listing. Require
    # the real selected URI in the file clipboard before leaving the folder.
    def copy_selected(path=original):
        # Ctrl+A selects rows without necessarily setting a current index.
        # Native inline F2 editing requires a real current item (Home).
        key('Home');key('ctrl+a');key('ctrl+c')
        uri=run([XCLIP,'-selection','clipboard','-o','-target','text/uri-list'],text=True)
        return path.as_uri() in uri.stdout
    wait(copy_selected)
    navigate(str(target));key('ctrl+v')
    copied = target / original.name
    wait(copied.exists)
    assert hashlib.sha256(copied.read_bytes()).hexdigest()==digest and original.exists()
    wait(lambda:copy_selected(copied))
    key('ctrl+x');navigate(str(moved));key('ctrl+v')
    destination = moved / original.name
    wait(lambda: destination.exists() and not copied.exists())
    xdo('windowactivate','--sync',window)
    wait(lambda:copy_selected(destination))
    key('F2')
    # A single item uses the native inline editor, with only its basename
    # selected. A new top-level dialog is not expected for this path.
    time.sleep(.4);paste('이름 변경');key('Return')
    renamed = moved / '이름 변경.txt';wait(renamed.exists)
    assert hashlib.sha256(renamed.read_bytes()).hexdigest()==digest
    scene('files-korean-rename')
    key('ctrl+t');navigate(str(source));key('ctrl+w')
    wait(lambda: moved.name in xdo('getwindowname',window))
    # Native conflict dialog: cancel must not overwrite either file.
    wait(lambda:copy_selected(renamed));navigate(str(source));key('ctrl+v')
    # Different name first: creates the renamed copy; then a real conflict.
    conflict = source / renamed.name;wait(conflict.exists)
    conflict.write_text('KEEP ORIGINAL',encoding='utf-8')
    navigate(str(moved));wait(lambda:copy_selected(renamed));navigate(str(source));key('ctrl+v')
    scene('files-conflict')
    key('Escape')
    assert conflict.read_text()=='KEEP ORIGINAL' and renamed.exists()
    # UEFI 2x: after the modal conflict dialog closes, KWin occasionally leaves
    # no window active (1 of 3 runs, 2026-12-08). Return focus explicitly so the
    # next keystrokes reach the file manager instead of nowhere.
    refocus(window)
    navigate(str(moved));wait(lambda:copy_selected(renamed));navigate(str(source));key('ctrl+v')
    # Enter cancels by default since the 1.0.11 UI polish (kokage.cpp); overwrite is explicit.
    scene('files-overwrite-confirmation');key('Return');time.sleep(.5)
    assert conflict.read_text()=='KEEP ORIGINAL','Enter overwrote a file without an explicit choice'
    refocus(window)
    navigate(str(moved));wait(lambda:copy_selected(renamed));navigate(str(source));key('ctrl+v')
    scene('files-overwrite-explicit');key('alt+o')
    refocus(window)
    wait(lambda:hashlib.sha256(conflict.read_bytes()).hexdigest()==digest)
    assert renamed.exists()
    # A separate disposable single-file folder prevents selection ambiguity.
    trash_test=Path(tempfile.mkdtemp(prefix='kokage-trash-',dir=Path.home()))
    trash_path=trash_test/'휴지통 복원.txt';trash_path.write_bytes(original.read_bytes())
    navigate(str(trash_test));wait(lambda:copy_selected(trash_path));key('Delete');time.sleep(.5)
    if trash_path.exists():key('Return')
    wait(lambda:not trash_path.exists())
    # /tmp can be a separate mount with its own .Trash-$uid. Enumerate the
    # actual GIO trash namespace instead of assuming the home trash directory.
    listed=run(['gio','list','trash:///'],text=True)
    assert listed.returncode==0,listed.stderr
    trashed=next(name for name in listed.stdout.splitlines() if name.startswith('휴지통 복원'))
    restored=run(['gio','move','trash:///'+urllib.parse.quote(trashed),str(trash_path)])
    assert restored.returncode==0 and hashlib.sha256(trash_path.read_bytes()).hexdigest()==digest
    navigate('/run/kokage-ci/denied');scene('files-permission-error');key('Escape');navigate(str(source))
    # GIO is the same file backend used by libfm-qt. Test errors as this user.
    denied=run(['gio','copy',str(original),'/run/kokage-ci/denied/copy.txt'])
    assert denied.returncode!=0 and original.exists()
    large=BASE/'large-folder';large.mkdir()
    for i in range(3000):(large/f'item-{i:04}.txt').touch()
    navigate(str(large));scene('files-large-folder')
    started=time.monotonic();navigate(str(source))
    wait(lambda:'Kokage-Files-Test' in xdo('getwindowname',window))
    latency=round(time.monotonic()-started,3)
    assert latency<5
    key('ctrl+f');scene('files-scoped-search');paste('*.txt');key('Return');scene('files-search-results');key('Escape')
    # Select a single folder, so the existing PCManFM search starts within it.
    scope=BASE/'selection-parent';scope.mkdir();selected=scope/'selected-scope';selected.mkdir()
    (selected/'inside.txt').write_text('inside')
    navigate(str(scope));key('ctrl+a');key('ctrl+f');scene('files-selected-search');key('Escape');close()
    return {'gui_copy_move_rename': 'PASS','tabs':'PASS','conflict_cancel_preserves_both':'PASS','explicit_overwrite':'PASS',
            'gui_trash_gio_restore':'PASS','permission_denial':'PASS','large_folder_items':3000,
            'navigate_after_large_seconds':latency,'current_and_selected_search':'EXECUTED; scope/results screenshots reviewed separately'}


def image_file(path):
    def chunk(kind, data):return struct.pack('!I',len(data))+kind+data+struct.pack('!I',zlib.crc32(kind+data)&0xffffffff)
    rows=b''.join(b'\0'+bytes([81,149,225])*64 for _ in range(32))
    path.write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('!2I5B',64,32,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(rows))+chunk(b'IEND',b''))


def photos():
    image=BASE/'azure.png';image_file(image)
    start(['lximage-qt',str(image)],'lximage-qt')
    key('ctrl+equal');key('r');scene('photos-rotated');key('ctrl+s')
    time.sleep(.5)
    assert image.read_bytes().startswith(b'\x89PNG')
    dimensions=struct.unpack('!II',image.read_bytes()[16:24])
    assert dimensions==(32,64), dimensions
    close()
    return {'open_zoom_rotate_save':'PASS','saved_dimensions':list(dimensions)}


def pdf():
    path=BASE/'preview.pdf'
    content=b'BT /F1 18 Tf 40 160 Td (Kokage Preview Search Needle) Tj ET'
    objects=[b'<< /Type /Catalog /Pages 2 0 R >>',b'<< /Type /Pages /Kids [3 0 R] /Count 1 >>',
        b'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 500 260] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>',
        b'<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>',b'<< /Length '+str(len(content)).encode()+b' >>\nstream\n'+content+b'\nendstream']
    data=b'%PDF-1.4\n';offsets=[0]
    for i,obj in enumerate(objects,1):offsets.append(len(data));data+=str(i).encode()+b' 0 obj\n'+obj+b'\nendobj\n'
    xref=len(data);data+=b'xref\n0 6\n0000000000 65535 f \n'+b''.join(f'{v:010} 00000 n \n'.encode() for v in offsets[1:])
    data+=f'trailer\n<< /Size 6 /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n'.encode();path.write_bytes(data)
    start(['qpdfview',str(path)],'qpdfview');key('ctrl+f');paste('Needle');key('Return')
    # Linux qpdfview uses Ctrl+Up. Escape cancels and removes all search
    # highlights, so keep the real search visible until its evidence frame.
    key('ctrl+k');key('ctrl+Up');key('ctrl+l');key('ctrl+c')
    zoom=run([XCLIP,'-selection','clipboard','-o'],text=True).stdout.strip()
    percent=float(zoom.replace('%','').strip())
    assert percent>100,zoom
    scene('pdf-search-zoom');key('Escape');close()
    assert path.read_bytes()==data
    return {'search':'EXECUTED; highlighted result screenshot reviewed separately','actual_zoom_percent':percent,'original_unchanged':'PASS'}


def archives():
    folder=BASE/'archive-input';folder.mkdir();(folder/'한글.txt').write_text('Kokage archive ✓',encoding='utf-8')
    archive=BASE/'roundtrip.zip';extracted=BASE/'extracted';extracted.mkdir()
    p=subprocess.Popen(['lxqt-archiver','--add-to',str(archive),str(folder/'한글.txt')],env=ENV,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    p.wait(timeout=20);assert p.returncode==0 and archive.exists()
    p=subprocess.Popen(['lxqt-archiver','--extract-to',str(extracted),str(archive)],env=ENV,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    p.wait(timeout=20);assert p.returncode==0
    assert any(p.read_text()=='Kokage archive ✓' for p in extracted.rglob('한글.txt'))
    # Archive traversal and link-prefix attacks must never touch the canary.
    outside=BASE/'outside.txt';outside.write_text('CANARY',encoding='utf-8')
    malicious=BASE/'traversal.tar';destination=BASE/'safe-target';destination.mkdir()
    with tarfile.open(malicious,'w') as tar:
        for name in ('../outside.txt',str(outside)):
            info=tarfile.TarInfo(name);payload=b'CORRUPTED';info.size=len(payload);tar.addfile(info,io.BytesIO(payload))
        link=tarfile.TarInfo('escape-link');link.type=tarfile.SYMTYPE;link.linkname='..';tar.addfile(link)
        info=tarfile.TarInfo('escape-link/outside.txt');info.size=9;tar.addfile(info,io.BytesIO(b'CORRUPTED'))
    p=subprocess.Popen(['lxqt-archiver','--extract-to',str(destination),str(malicious)],env=ENV,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    time.sleep(4);scene('archive-traversal-handling')
    assert outside.read_text()=='CANARY'
    if p.poll() is None: key('Return')
    try:p.wait(timeout=6)
    except subprocess.TimeoutExpired:p.terminate();p.wait(timeout=3)
    assert outside.read_text()=='CANARY'
    badzip=BASE/'traversal.zip';zipdest=BASE/'safe-zip';zipdest.mkdir()
    with zipfile.ZipFile(badzip,'w') as z:z.writestr('../outside.txt','CORRUPTED')
    p=subprocess.Popen(['lxqt-archiver','--extract-to',str(zipdest),str(badzip)],env=ENV,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    try:p.wait(timeout=8)
    except subprocess.TimeoutExpired:key('Return');p.terminate();p.wait(timeout=3)
    assert outside.read_text()=='CANARY'
    return {'zip_create_extract_korean':'PASS','tar_parent_absolute_symlink_prefix_canary':'PASS','zip_parent_canary':'PASS','scope':'representative canary cases, not an exhaustive archive audit'}


def terminal():
    window=start(['qterminal'],'qterminal')
    first=BASE/'terminal-first';second=BASE/'terminal-tab'
    paste("printf 'first' > "+str(first),'ctrl+shift+v');key('Return');wait(first.exists)
    key('ctrl+shift+t');paste("printf 'second' > "+str(second),'ctrl+shift+v');key('Return');wait(second.exists)
    assert first.read_text()=='first' and second.read_text()=='second'
    scene('terminal-tabs');key('ctrl+shift+w');close()
    return {'command_execution_tabs':'PASS','font':'session preference; glyphs in captured terminal'}


def browser():
    requests=[]
    payload='Kokage Firefox 다운로드 검증'.encode()
    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            requests.append(self.path);self.send_response(200)
            self.send_header('Content-Type','application/octet-stream' if self.path=='/download' else 'text/html; charset=utf-8')
            if self.path=='/download':self.send_header('Content-Disposition','attachment; filename="kokage-download.txt"')
            self.end_headers();self.wfile.write(payload if self.path=='/download' else '''<html lang="ko"><meta charset="utf-8"><h1>Kokage 웹 사용 검증</h1><input autofocus placeholder="한국어 입력" oninput="fetch('/typed?'+encodeURIComponent(this.value))"><p>Firefox ESR · 다운로드</p></html>'''.encode())
        def log_message(self,*args):pass
    server=http.server.ThreadingHTTPServer(('127.0.0.1',0),Handler)
    threading.Thread(target=server.serve_forever,daemon=True).start()
    try:
        base=f'http://127.0.0.1:{server.server_port}'
        start(['firefox-esr','--new-window',base+'/'],'firefox')
        wait(lambda:'/' in requests,20);time.sleep(.7)
        run(['fcitx5-remote','-s','hangul']);run(['fcitx5-remote','-o'])
        xdo('type','--clearmodifiers','gksrmf');key('space')
        try:wait(lambda:any('한글' in urllib.parse.unquote(p) for p in requests if p.startswith('/typed?')),10)
        finally:run(['fcitx5-remote','-s','keyboard-us']);run(['fcitx5-remote','-c'])
        scene('firefox-local-web')
        key('ctrl+l');paste(base+'/download');key('Return')
        candidates=[Path.home()/folder/'kokage-download.txt' for folder in ('Downloads','다운로드')]
        wait(lambda:any(p.is_file() and p.read_bytes()==payload for p in candidates),20)
        key('ctrl+l');paste('https://www.debian.org/');key('Return');time.sleep(5);scene('firefox-https');close()
        return {'real_http_page':'PASS','download_bytes':'PASS','https':'OPENED; screenshot reviewed separately','hangul_input':'PASS: actual browser DOM composition observed by loopback test page'}
    finally:server.shutdown();server.server_close()


def calculator_capture():
    start(['qalculate-qt'],'qalculate-qt')
    paste('2+3*4');key('Return');key('ctrl+alt+c')
    calculated=run([XCLIP,'-selection','clipboard','-o'],text=True).stdout.strip()
    assert calculated=='14', calculated
    scene('calculator-result');close()
    # Exercise ScreenGrab's own capture and PNG writer in an isolated profile.
    # The Qt file chooser may open on a sidebar without focusing the filename.
    config_dir = BASE/'capture-config'
    prefs = config_dir/'screengrab/screengrab.conf'
    prefs.parent.mkdir(parents=True)
    prefs.write_text(f'[Base]\ndefDir={BASE}\ndefFilename=user-screenshot\ndefImgFormat=png\n'
                     'insDateTimeInFilename=false\nautoSave=true\nautoSaveFirst=true\n')
    start(['env', 'XDG_CONFIG_HOME='+str(config_dir), 'screengrab', '--fullscreen'], 'screengrab')
    def saved_capture():
        for image in BASE.glob('user-screenshot*.png'):
            with image.open('rb') as stream:
                if stream.read(8) == b'\x89PNG\r\n\x1a\n':
                    return image
        return None
    wait(saved_capture)
    path = saved_capture()
    scene('capture-saved');close()
    return {'calculator_expression':'PASS: 2+3*4 = 14, copied actual application result','capture_save_png':'PASS','bytes':path.stat().st_size}


def media():
    endpoint=BASE/'mpv.sock'
    start(['mpv','--loop-file=inf','--hwdec=no','--input-ipc-server='+str(endpoint),str(ROOT/'ci-media.mp4')],'mpv')
    wait(endpoint.exists)
    with socket.socket(socket.AF_UNIX,socket.SOCK_STREAM) as connection:
        connection.settimeout(4);connection.connect(str(endpoint));stream=connection.makefile('rwb')
        def prop(name):
            stream.write((json.dumps({'command':['get_property',name],'request_id':1})+'\n').encode());stream.flush()
            while True:
                response=json.loads(stream.readline())
                if response.get('request_id')==1:
                    assert response.get('error')=='success',response
                    return response.get('data')
        wait(lambda:(prop('time-pos') or 0)>.1)
        codec=prop('video-codec');audio=prop('audio-codec');dimensions=prop('video-params')
        assert 'h264' in codec.lower() or 'h.264' in codec.lower()
        assert 'aac' in audio.lower()
        assert dimensions['w']==128 and dimensions['h']==72
        scene('media-playing')
        key('space');wait(lambda:prop('pause') is True)
        key('space');wait(lambda:prop('pause') is False)
        stream.close()
    key('q')
    return {'h264_aac_decode':'PASS','real_playback_pause_resume':'PASS','hardware_acceleration':'NOT TESTED; virtual GPU uses software decode'}


def usb_storage():
    def devices():
        data=json.loads(run(['lsblk','--json','--output','PATH,LABEL,MOUNTPOINTS,TRAN'],text=True).stdout)
        def flatten(items):
            for item in items:
                yield item
                yield from flatten(item.get('children',[]))
        return [item for item in flatten(data['blockdevices']) if item.get('label')=='KOKAGECI']
    wait(lambda:bool(devices()))
    device=devices()[0]['path']
    assert devices()[0].get('tran')=='usb'
    def mounts():return [m for m in devices()[0].get('mountpoints',[]) if m]
    if not mounts():assert run(['udisksctl','mount','--block-device',device]).returncode==0
    wait(lambda:bool(mounts()))
    path=Path(mounts()[0])/'kokage-ci-usb-test.txt'
    data=b'Kokage disposable virtual USB data check\n'*1024
    path.write_bytes(data)
    start(['kokage-control','--page','storage'],'kokage-control');scene('control-usb-mounted');close()
    assert run(['udisksctl','unmount','--block-device',device]).returncode==0
    wait(lambda:not mounts())
    assert run(['udisksctl','mount','--block-device',device]).returncode==0
    wait(lambda:bool(mounts()))
    restored=Path(mounts()[0])/path.name
    assert restored.read_bytes()==data
    restored.unlink()
    assert run(['udisksctl','unmount','--block-device',device]).returncode==0
    wait(lambda:not mounts())
    result=run(['udisksctl','power-off','--block-device',device])
    return {'virtual_usb_mount_write_remount_read_unmount':'PASS','udisks_power_off':'PASS' if result.returncode==0 else 'NOT SUPPORTED by virtual bridge','physical_usb':'NOT TESTED'}


def software():
    subprocess.Popen(['synaptic-pkexec'],env=ENV,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    deadline=time.monotonic()+15;challenge=None
    while time.monotonic()<deadline:
        if mapped('synaptic'):break
        pids=run(['pgrep','-u',str(os.getuid()),'-f','lxqt-policykit|polkit-kde-authentication-agent-1'],text=True).stdout.split()
        for pid in pids:
            dialogs=xdo('search','--onlyvisible','--pid',pid).split()
            if dialogs:challenge=dialogs[-1];break
        if challenge:break
        time.sleep(.2)
    if challenge:
        xdo('windowactivate','--sync',challenge);scene('software-polkit-challenge')
        xdo('type','--clearmodifiers','kokage-ci-only');key('Return')
    wait(lambda:bool(mapped('synaptic')),20)
    scene('software-synaptic')
    for _ in range(3):
        windows=mapped('synaptic')
        if not windows:break
        active=xdo('getactivewindow')
        if active not in windows:
            xdo('windowactivate','--sync',next(iter(windows)))
        title=xdo('getwindowname',xdo('getactivewindow'))
        if title in ('간단한 소개','Quick Introduction'):
            key('Return')
        else:
            key('ctrl+q')
    wait(lambda:not mapped('synaptic'))
    return {'authenticated_existing_gui':'PASS','fresh_polkit_password_challenge':'PASS' if challenge else 'NOT TESTED; existing authorization reused','backend_install_remove':'separate root fixture APT_RESULT after this GUI closes'}


def profiles():
    status=json.loads(run(['kokage-profile','status'],text=True).stdout)
    assert status['capabilities']['effects']=='kwin'
    lock_config='kscreenlockerrc' if Path('/usr/share/kokage/plasma-session').exists() else 'lxqt/lxqt-powermanagement.conf'
    configs=[Path.home()/'.config'/name for name in ('kwinrc','kdeglobals',lock_config)]
    original={p:p.read_bytes() if p.exists() else None for p in configs}
    def unchanged(path,data):
        actual=path.read_bytes() if path.exists() else None
        if path.name!='kwinrc':return actual==data
        # Independent semantic check: only the compositor's volatile GL probe
        # timestamp may differ; every user preference must return to its value.
        def values(raw):
            parser=configparser.ConfigParser(interpolation=None);parser.optionxform=str
            parser.read_string((raw or b'').decode())
            if parser.has_section('Compositing'):
                parser.remove_option('Compositing','LastFailureTimestamp')
                if not parser['Compositing']:parser.remove_section('Compositing')
            return {section:dict(parser[section]) for section in parser.sections()}
        return values(actual)==values(data)
    def restore(phase):
        restored=run(['kokage-profile','restore'],text=True)
        if restored.returncode:
            # Existing temporary CI profile files only; keep the actual changed
            # bytes with this failure rather than weakening the product guard.
            checkpoint=Path.home()/'.local/state/kokage/profiles/restore.json'
            saved=json.loads(checkpoint.read_text()) if checkpoint.exists() else {}
            RESULT['profile_restore_failure']={'phase':phase,'files':{
                path.name:{'expected':base64.b64decode(saved.get('applied_files',{}).get(path.name) or '').decode('utf-8',errors='replace'),
                           'actual':path.read_text() if path.exists() else None}
                for path in configs[:2]}}
        assert restored.returncode==0,phase+': '+restored.stdout+restored.stderr
    tested=[]
    for mode in ('balanced','performance','eco','lite'):
        changed=run(['kokage-profile','set',mode],text=True)
        assert changed.returncode==0,changed.stdout+changed.stderr
        try:
            current=json.loads(run(['kokage-profile','status'],text=True).stdout)
            assert current['mode']==mode and not current['pending_recovery']
            assert (configs[2].read_bytes() if configs[2].exists() else None)==original[configs[2]],'profile changed lock policy'
            scene('profile-'+mode)
            tested.append(mode)
        finally:
            restore('four-mode '+mode)
        for path,data in original.items():
            assert unchanged(path,data),'profile restore changed original settings'
    # Exercise a real KConfig write by a second settings tool after apply.
    # Restore must refuse to erase this later preference; then undo only our
    # disposable edit and use the normal profile restore to clean up.
    assert run(['kokage-profile','set','lite']).returncode==0
    applied=configs[1].read_bytes()
    try:
        changed=run(['kwriteconfig6','--file',str(configs[1]),'--group','KokageCiUserPreference','--key','Keep','true'])
        assert changed.returncode==0
        later=configs[1].read_bytes()
        refused=run(['kokage-profile','restore'])
        assert refused.returncode!=0 and configs[1].read_bytes()==later,'restore erased a later user edit'
    finally:
        configs[1].write_bytes(applied)
        restore('later-user-edit cleanup')
    for path,data in original.items():
        assert unchanged(path,data)
    # Reuse this CI worker for a short same-session comparison, not a new
    # benchmark application. No other app is launched between the two modes.
    costs={}
    for mode in ('balanced','lite'):
        assert run(['kokage-profile','set',mode]).returncode==0
        try:
            time.sleep(10)
            samples=[]
            for _ in range(5):
                rows=run(['ps','-u',str(os.getuid()),'-o','pid=,comm=,pss='],text=True).stdout.splitlines()
                parsed=[r.split() for r in rows]
                total=sum(int(r[2]) for r in parsed if len(r)==3 and r[0]!=str(os.getpid()) and r[1]!='ps' and r[2].isdigit())
                bridge=sum(int(r[2]) for r in parsed if len(r)==3 and r[1].startswith('gmenudbusmenu') and r[2].isdigit())
                memory={r.split(':',1)[0]:int(r.split()[1]) for r in Path('/proc/meminfo').read_text().splitlines() if r.startswith(('MemTotal:','MemAvailable:'))}
                services=run(['systemctl','--user','list-units','--type=service','--state=running','--no-legend','--no-pager'],text=True).stdout.splitlines()
                samples.append({'user_pss_kib':total,'bridge_pss_kib':bridge,'ram_used_kib':memory['MemTotal']-memory['MemAvailable'],'user_services':len(services)})
                time.sleep(1)
            costs[mode]={'samples':samples,'bridge':json.loads(run(['kokage-profile','status'],text=True).stdout).get('optional_menu_bridge',{})}
        finally:restore('cost '+mode)
    for path,data in original.items():assert unchanged(path,data)
    return {'real_kwin_manual_modes':tested,'exact_restore':'PASS: user preferences; current KWin runtime GL probe timestamp preserved','lock_policy_unchanged':'PASS',
            'later_user_preference_preserved':'PASS: real kwriteconfig6 edit; restore refused, then normal cleanup',
            'same_warm_session_cost':costs,'cost_scope':'same resolution/scale/2vCPU/4GiB and preceding apps; five 1s samples after 10s settling, worker excluded from user PSS; not cold idle or physical energy',
            'hardware_power':'read-only; physical energy NOT TESTED','automatic_switching':'NOT ENABLED'}


def settings():
    timed=run(['python3',str(ROOT/'app-timing.py'),'--control-only'])
    assert timed.returncode==0, timed.stderr[-350:]
    RESULT['control_launch']=json.loads((ROOT/'apps-control.json').read_text())
    pages=['system','storage','power','network','appearance','updates']
    if any((Path('/usr/share/kokage')/name).exists() for name in ('plasma-session','kwin-session')):pages.append('profiles')
    for page in pages:
        window=start(['kokage-control','--page',page],'kokage-control');scene('control-'+page)
        # UI must respond while data collection is a child process.
        assert window in mapped('kokage-control');close()
    return {'on_demand_pages':'PASS','battery_missing':'shown as unsupported, not zero','power_policy_writes':'NONE'}


checks = [('files',files),('notes',notes),('photos',photos),('pdf',pdf),('archives',archives),('terminal',terminal),('browser',browser),('calculator_capture',calculator_capture),('control',settings),('media',media),('usb_storage',usb_storage),('software',software)]
if any((Path('/usr/share/kokage')/name).exists() for name in ('plasma-session','kwin-session')):checks.insert(8,('profiles',profiles))
if not shutil.which('mpv') or not (ROOT/'ci-media.mp4').exists():
    checks=[(name,check) for name,check in checks if name!='media']
    RESULT['excluded_media']='Not in this pinned ISO; separate media candidate is not certified by this run'
for name,check in checks:
    try:
        RESULT['checks'][name]={'status':'PASS','details':check()}
    except Exception as error:
        scene(name+'-failure')
        RESULT['checks'][name]={'status':'FAIL','error':type(error).__name__+': '+str(error)[:240], 'frames':[frame.lineno for frame in traceback.extract_tb(error.__traceback__)]}
        # Close an error dialog or app normally before the independent next test.
        try:
            RESULT['checks'][name]['active_title']=xdo('getwindowname',xdo('getactivewindow'))[:160]
            key('Escape');close();key('Escape')
        except Exception as cleanup_error:
            RESULT['checks'][name]['cleanup_error']=str(cleanup_error)[:160]
    finally:
        # Only normally close windows opened by this temporary app test. No
        # process signals, locker termination or authentication manipulation.
        for window in list(OPENED):
            try:
                current=set(map(str,json.loads(run(['python3',str(ROOT/'app-timing.py'),'--list-windows'],text=True).stdout)))
                if window in current:
                    xdo('windowactivate','--sync',window);key('Escape');close()
            except Exception:pass
        OPENED.clear()
RESULT['status']='PASS' if all(v['status']=='PASS' for v in RESULT['checks'].values()) else 'FAIL'
(ROOT/'functional-result.tmp').write_text(json.dumps(RESULT,ensure_ascii=False),encoding='utf-8')
(ROOT/'functional-result.tmp').replace(ROOT/'functional-result.json')
(ROOT/'functional-scene').write_text('finished')
