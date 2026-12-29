"""Consume only the recorded RGB stream. No simulation, named task or joint state input."""
import hashlib,sys,json
from pathlib import Path
import numpy as np
import cv2
import brain
cv2.setNumThreads(1)
def replay(folder):
    ctrl=brain.Policy()
    images=sorted(folder.glob('frame-*.png'))
    info=json.loads((folder/'record.json').read_text())
    commands=[]
    seen=[]
    for tick in range({'cube':772,'marker':270}.get(info['task'],370)):
        image=None
        if ctrl.need():
            image=cv2.imread(str(images[len(seen)]))[:,:,::-1].copy()
            assert image.shape==(840,1280,3)
            seen.append(tick)
        commands.append(ctrl.command(image))
    assert len(seen)==len(images) and seen==info['ticks']
    assert 'mujoco' not in sys.modules
    q=np.stack(commands)
    expected=np.load(folder/'commands.npy',allow_pickle=False)
    assert hashlib.sha256(expected.tobytes()).hexdigest()==info['sha256']
    assert np.array_equal(q,expected)
    print(folder.name,len(seen),'RGB frames,',q.size,'identical controls')
if __name__=='__main__':
    traces=sorted((Path(__file__).parent/'traces').glob('*/record.json'))
    assert len(traces)>=11
    for path in traces:replay(path.parent)
