from pathlib import Path
import subprocess

from PIL import Image
import pytest

from engine.composite import TRANSITIONS, transform
from engine.media import probe
from app.review import repair_targets


@pytest.fixture(scope="module")
def clips(tmp_path_factory):
    root=tmp_path_factory.mktemp("shots")
    for i,source in enumerate(["testsrc2","smptebars"]):
        subprocess.run(["ffmpeg","-loglevel","error","-f","lavfi","-i",source+"=s=180x320:r=24",
                        "-frames:v","24","-c:v","libx264","-pix_fmt","yuv420p",str(root/f"{i}.mp4")],check=True)
    Image.new("RGBA",(128,128),(225,90,40,180)).save(root/"badge.png")
    return root


@pytest.mark.parametrize("transition",sorted(TRANSITIONS))
def test_transition_lengths(clips,transition,tmp_path):
    result=transform(clips/"1.mp4",clips/"0.mp4",{"transition":transition},(180,320),24,24,
                     tmp_path/"cut.mp4",lambda:False)
    assert int(probe(result)["streams"][0]["nb_frames"])==24


@pytest.mark.parametrize("layout",["logo","pip","split"])
def test_layer_placement(clips,layout,tmp_path):
    scene={"layout":layout,"overlay_path":str(clips/"badge.png"),"look":"bloom","transition":"push",
           "opacity":.85,"keyframes":[{"t":0,"x":.03,"y":.1},{"t":.9,"x":.55,"y":.3}]}
    result=transform(clips/"1.mp4",clips/"0.mp4",scene,(180,320),24,24,tmp_path/"cut.mp4",lambda:False)
    assert int(probe(result)["streams"][0]["nb_frames"])==24


def test_repair_only_targets_generated_shot():
    timeline={"visual_provider":"runway","scenes":[
        {"start":0,"duration":3,"asset_path":"original.mp4","asset_id":"owned"},
        {"start":3,"duration":4,"asset_path":"generated.mp4"}]}
    targets=list(repair_targets(timeline,{"black_frame_times":[.5,3,3.5]},{"issues":[]}))
    assert [i for i,_ in targets]==[1]


def test_changing_size_alpha_and_picture_hold(clips,tmp_path):
    import numpy as np
    Image.new("RGBA",(100,100),(255,0,0,255)).save(tmp_path/"red.png")
    scene={"layout":"logo","overlay_path":str(tmp_path/"red.png"),"overlay_width":.30,
           "keyframes":[{"t":0,"x":.1,"y":.2,"scale":.4,"opacity":0},
                        {"t":.75,"x":.1,"y":.2,"scale":1.7,"opacity":1}]}
    result=transform(clips/"1.mp4",None,scene,(180,320),24,24,tmp_path/"cut.mp4",lambda:False)
    def read(path):
        raw=subprocess.check_output(["ffmpeg","-loglevel","error","-i",str(path),"-f","rawvideo",
                                     "-pix_fmt","rgb24","pipe:1"],timeout=20)
        return np.frombuffer(raw,dtype=np.uint8).reshape(24,320,180,3).astype(float)
    frames=read(result)
    assert frames[0,85,37,1]>100 and frames[-1,85,37,1]<30
    assert frames[6,85,97,1]>90 and frames[-1,85,97,1]<30
    hold=read(transform(clips/"0.mp4",None,{"freeze_tail":.5},(180,320),24,24,
                        tmp_path/"hold.mp4",lambda:False))
    assert np.abs(hold[-1]-hold[-9]).mean()<1
    assert np.abs(hold[1]-hold[10]).mean()>2


def test_jpeg_levels_in_footage_and_overlay(clips,tmp_path):
    from engine.render import source_clip
    photo=tmp_path/"full-range.jpg"
    Image.new("RGB",(216,384),(245,245,245)).save(photo)
    base=tmp_path/"photo.mp4"
    source_clip(photo,{"fps":24},{},24,(180,320),base,lambda:False)
    layer=transform(clips/"0.mp4",None,{"overlay_path":str(photo),"look":"cool"},
                    (180,320),24,24,tmp_path/"composite.mp4",lambda:False)
    for path in (base,layer):
        stream=probe(path)["streams"][0]
        assert stream["pix_fmt"]=="yuv420p" and stream.get("color_range")!="pc"
