"""Record RGB and post-step state. Render a spectator view after scoring."""
from pathlib import Path
import subprocess

SIZE = (1152, 688)
TITLES = {
    "plain": "Arrange J E P A", "push": "Recover on approach",
    "late": "Recover during descent", "cube": "Turn one cube layer",
    "marker": "Stand two markers in cups", "buds": "Dock earbuds and close the lid",
}
CAMERAS = {
    "marker": (-102, -36, 1.18, (0, .094, .08)),
    "buds": (90, -65, .80, (0, .03, .043)),
    "cube": (-122, -38, .66, (-.094, .004, .073)),
}


class Recorder:
    """Expose the same camera API and store exactly the frames the policy requested."""
    def __init__(self, task, seed, camera):
        self.task, self.seed, self.camera = task, seed, camera
        self.frames = []
        self.states = []

    @property
    def n(self):
        return self.camera.n

    def reset(self, *args):
        self.camera.reset(*args)

    def view(self, data):
        from PIL import Image
        rgb = self.camera.view(data)
        thumbnail = Image.fromarray(rgb).resize((320, 210), Image.Resampling.LANCZOS)
        self.frames.append((data.time, thumbnail))
        return rgb

    def __call__(self, model, data, tick, *unused):
        if tick % 2:
            self.states.append((data.time, data.qpos.copy(), len(self.frames) - 1))


def render(clip, score, index, total):
    from PIL import Image, ImageDraw
    from certify import make, mj, trial
    from film import BG, DIM, GOLD, INK, JADE, font, numbers
    from report import FACES

    task = clip.task
    model = make(task)
    model.vis.global_.fovy = 34
    model.vis.quality.shadowsize = 1024
    data = mj.MjData(model)
    trial.set_targets(data, task, clip.seed)
    view = mj.MjvCamera()
    view.azimuth, view.elevation, view.distance, view.lookat[:] = CAMERAS.get(
        task, (90, -64, 1.19, (0, .01, .054))
    )
    title = TITLES[task]
    if task == "cube":
        title += f"   /   {FACES[score['face']]} up"
    shown_seed = str(clip.seed)
    if len(shown_seed) > 22:
        shown_seed = shown_seed[:10] + "..." + shown_seed[-8:]
    with mj.Renderer(model, height=544, width=768) as renderer:
        for time, q, frame_index in clip.states:
            data.qpos[:] = q
            data.time = time
            mj.mj_forward(model, data)
            renderer.update_scene(data, view)
            page = Image.new("RGB", SIZE, BG)
            page.paste(Image.fromarray(renderer.render()), (0, 76))
            when, frame = clip.frames[frame_index]
            page.paste(frame, (800, 131))
            draw = ImageDraw.Draw(page)

            def text(x, y, value, size=18, color=INK, bold=False, anchor="lm"):
                draw.text((x, y), value, font=font(size, bold), fill=color, anchor=anchor)

            text(24, 38, f"{index:02} / {total:02}", 20, JADE, True)
            text(132, 38, title, 31, INK, True)
            text(800, 38, "4,948 B   /   RGB policy + camera", 18, JADE, True)
            text(800, 101, "LATEST INPUT", 15, DIM, True)
            text(1120, 101, f"{frame_index + 1} of {len(clip.frames)}", 16, JADE, True, "rm")
            text(800, 367, f"Captured at {when:.2f} s", 17)
            text(1120, 367, "1280 × 840", 16, DIM, False, "rm")
            draw.line((800, 399, 1120, 399), fill="#41515e")
            for i, (name, value) in enumerate(numbers(task, q, data)):
                text(800, 439 + 46*i, name, 15, DIM, True)
                text(1120, 439 + 46*i, value, 23, INK, True, "rm")
            text(800, 551, "EPISODE RESULT", 15, DIM, True)
            text(800, 594, "PASS" if score["ok"] else "FAIL", 32, JADE if score["ok"] else GOLD, True)
            if task in ("push", "late") and time >= score["push_s"]:
                text(1120, 594, f"Pushed {score['target']}", 18, GOLD, True, "rm")
            text(24, 655, "MuJoCo spectator view   /   1×", 17)
            draw.rectangle((306, 653, 625, 657), fill="#41515e")
            draw.rectangle((306, 653, 306 + 319*time/clip.states[-1][0], 657), fill=JADE)
            text(744, 655, f"{time:.2f} s", 17, INK, False, "rm")
            text(800, 655, f"Seed {shown_seed}", 17)
            yield page.tobytes()


def encode(path: Path, clips):
    import imageio_ffmpeg
    temp = path.with_suffix(".partial.mp4")
    cmd = [
        imageio_ffmpeg.get_ffmpeg_exe(), "-loglevel", "error", "-y",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{SIZE[0]}x{SIZE[1]}",
        "-r", "25", "-i", "-", "-an", "-c:v", "libx264", "-threads", "2",
        "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p",
        "-movflags", "+faststart", str(temp),
    ]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
        for index, (clip, score) in enumerate(clips, 1):
            for frame in render(clip, score, index, len(clips)):
                proc.stdin.write(frame)
    if proc.returncode:
        raise RuntimeError(f"Video encoder exited with {proc.returncode}")
    temp.replace(path)
