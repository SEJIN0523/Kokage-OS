"""Exercise actual broken-pipe cleanup and partial UART evidence handling."""
import base64
import socket
import sys
from vm_checks import QMP, evidence

if sys.platform.startswith('linux'):
    left,right=socket.socketpair()
    left.settimeout(1)
    qmp=QMP.__new__(QMP)
    qmp.socket=left
    qmp.stream=left.makefile('rwb')
    qmp.stream.write(b'buffered until close')
    left.shutdown(socket.SHUT_WR)
    right.close()
    qmp.close()
    assert left.fileno()==-1
    qmp.close()
    print('PASS: real Linux powered-off QMP transport cleanup')
else:
    print('NOT TESTED: real Unix QMP socket cleanup; checked by Linux CI')

frame='KOKAGE_FUNCTION_RESULT '+base64.b64encode('{"status":"PASS","ko":"한글"}'.encode()).decode()+'\r\n'
for end in range(len(frame)-1):
    try:evidence(frame[:end],'KOKAGE_FUNCTION_RESULT')
    except RuntimeError:pass
    else:raise AssertionError('partial UART frame accepted')
assert '한글' in evidence(frame,'KOKAGE_FUNCTION_RESULT')
print('PASS: incomplete UART frames are not parsed')
