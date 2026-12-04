"""키 입력 읽기 — ROS 없이 테스트할 수 있게 노드에서 떼어 냄.

함정 (통합 확인에서 발견): select 로 "읽을 것이 있나" 를 본 뒤 sys.stdin.read(1) 로 한 글자씩 읽으면,
파이썬 텍스트 버퍼가 이미 도착한 글자를 한꺼번에 가져간다. 그러면 운영체제 쪽에는 남은 것이 없어
select 가 False 를 돌려주고, 버퍼에 남은 글자(예: Space 비상 정지)는 다음 키를 누를 때까지 처리되지 않는다.
→ 파일 디스크립터에서 os.read 로 직접, 있는 만큼 모두 읽는다.
"""
import os
import select


def read_available(fd: int) -> str:
    """fd 에 지금 와 있는 글자를 모두 읽어 돌려준다. 없으면 '' (기다리지 않음)."""
    data = b""
    while select.select([fd], [], [], 0)[0]:
        chunk = os.read(fd, 1024)
        if not chunk:
            break
        data += chunk
    return data.decode(errors="ignore")
