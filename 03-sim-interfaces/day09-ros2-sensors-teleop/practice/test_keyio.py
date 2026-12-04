"""keyio 회귀 테스트 — 통합 확인에서 찾은 'Space 가 늦게 처리되는' 버그가 다시 생기지 않게."""
import os
import select

from keyio import read_available


def test_reads_every_waiting_key_in_one_call():
    r, w = os.pipe()
    os.write(w, b"sss ")
    assert read_available(r) == "sss "
    assert read_available(r) == ""          # 기다리지 않고 바로 돌아옴
    os.close(r), os.close(w)


def test_buffered_read_hides_waiting_keys():
    """버그 재현: 버퍼 있는 파일 객체로 1글자 읽으면 나머지가 select 에 안 보인다 (그래서 쓰면 안 됨)."""
    r, w = os.pipe()
    os.write(w, b"ss ")
    f = os.fdopen(r, "r")
    assert select.select([f], [], [], 0)[0]
    assert f.read(1) == "s"
    assert not select.select([f], [], [], 0)[0]   # 아직 "s " 가 남았는데 select 는 없다고 함
    f.close(), os.close(w)
