"""평가 중 정책이 받는 카메라 이미지를 저장한다 (강의 코드 파일은 고치지 않음).

평가 스크립트를 메모리에서 읽어, 정책을 부를 때마다 이미지를 가로채는 코드를 끼워 실행한다.
시뮬레이션 컨테이너 안에서 실행: python save_policy_view.py <평가 스크립트의 인자들>
환경 변수: EVAL_SCRIPT = lerobot_eval.py 경로 · FRAME_DIR = 저장할 폴더 · FRAME_EVERY = 몇 스텝마다 (기본 45)
"""
import os
import sys

HOOK = '''
def _install_hook():
    import os
    import numpy as np
    from PIL import Image
    out, every = os.environ["FRAME_DIR"], int(os.environ.get("FRAME_EVERY", "45"))
    os.makedirs(out, exist_ok=True)
    state = {"ep": 0, "n": 0}
    get_action, reset = GR00TRemotePolicy.get_action, GR00TRemotePolicy.reset

    def new_reset(self, *a, **k):
        state["ep"] += 1
        state["n"] = 0
        return reset(self, *a, **k)

    def new_get_action(self, joints, visual, *a, **k):
        if state["n"] % every == 0:
            for name, value in visual.items():
                img = value[0].detach().cpu().numpy()
                if img.ndim == 3 and img.shape[-1] in (3, 4):
                    img = img[..., :3]
                    if img.dtype != np.uint8:
                        img = (np.clip(img, 0, 1) * 255).astype(np.uint8)
                    Image.fromarray(img).save(f"{out}/ep{state['ep']:02d}_s{state['n']:03d}_{name}.png")
        state["n"] += 1
        return get_action(self, joints, visual, *a, **k)

    GR00TRemotePolicy.get_action, GR00TRemotePolicy.reset = new_get_action, new_reset


_install_hook()


def main():
'''

path = os.environ["EVAL_SCRIPT"]
src = open(path).read()
assert src.count("\ndef main():\n") == 1, "평가 스크립트의 모양이 달라짐"
exec(compile(src.replace("\ndef main():\n", HOOK, 1), path, "exec"), {"__name__": "__main__", "__file__": path})
