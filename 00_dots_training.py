import stim
import dots_util
import numpy as np
from pathlib import Path
from itertools import cycle
from psychopy import gui
from psychopy import core
from psychopy import event
from psychopy import visual
from psychopy import monitors
from exp_util import load_json


def abort():
    win.close()
    core.quit()

current_path = Path.cwd()

subj_settings = {
    "monitor": "lab",
    "settings": "experiment_settings.json",
    "monitor_settings": "monitor_settings.json"
}

prompt = gui.DlgFromDict(
    dictionary=subj_settings, 
    title="Dots Training"
)

# monitor setup
monitor_settings = load_json(subj_settings["monitor_settings"])
monitor_settings = monitor_settings[subj_settings["monitor"]]
w_px, h_px, w_cm, h_cm, d_cm = monitor_settings
mon = monitors.Monitor(subj_settings["monitor"])
mon.setWidth(w_cm)
mon.setDistance(d_cm)
mon.setSizePix((w_px, h_px))

# load exp settings
exp_settings = load_json(subj_settings["settings"])
dot_speed = exp_settings["dot_speed"]
dot_life = exp_settings["dot_life"]
n_sets = exp_settings["n_sets"]
n_dots = exp_settings["n_dots"]
radius = exp_settings["aperture_radius"]
background_color = exp_settings["background_color"]
fix_size = exp_settings["fixation_size"]
dot_size = exp_settings["dot_size"]

# dot direction to name mapping
mapping = {
    "left": 180.0,
    "right": 0.0
}


# window setup
win = visual.Window(
    [w_px, h_px],
    monitor=mon,
    units="deg",
    color=background_color,
    fullscr=True,
    allowGUI=False,
    winType="pyglet"
)

win.mouseVisible = False

# framerate
framerate = win.getActualFrameRate(
    nIdentical=10,
    nMaxFrames=200,
    nWarmUpFrames=10,
    threshold=1
)

framerate_int = int(round(framerate))
print(framerate, framerate_int)

# calculate exp settings
dot_frame_displacement = dot_speed / framerate_int

trial_duration = 2
n_frames = int(framerate * trial_duration)

level = 4
dir_mot = "left"

##### STIMULI #####
# dots
dots_stim = visual.ElementArrayStim(
    win,
    units="deg",
    fieldSize=(25.0, 25.0),
    nElements=n_dots,
    sizes=dot_size,
    colors=(1.0, 1.0, 1.0),
    colorSpace="rgb",
    elementMask="circle",
    sfs=0.0
)

# fixation point

fix_parts = stim.fixation_point(win, fix_size)

coherence_levels = np.linspace(0, 0.5, num=5)

text_str = ["direction of the dots"]
text_pos = [(-22, 14)]
text_stim = stim.labels(
    win, text_str, text_pos
)
text_stim[0].height = 0.4
text_stim[0].color = "#505050"

# precompute directions
precomputed_positions = {}
for ix, coherence in enumerate(coherence_levels):
    for direction in ["left", "right"]:
        settings = {
            "signal": [coherence, mapping[direction], dot_frame_displacement],
            "noise": [1 - coherence, 0.0, dot_frame_displacement]
        }

        positions = dots_util.generate_interleaved_trial(
            n_dots, radius, dot_life, n_frames, n_sets, settings
        )

        precomputed_positions[(ix, direction)] = positions

##### EXPERIMENT #####

win.flip()
core.wait(0.5)

while True:
    win.flip()
    # core.wait(0.5)
    dots = cycle(precomputed_positions[(level, dir_mot)])
    text_stim[0].text = f"{np.round(coherence_levels[level], 2)} {dir_mot}"
    while True:
        frame = next(dots)
        dots_stim.xys = frame
        dots_stim.draw()
        stim.draw(text_stim)
        stim.draw(fix_parts)
        win.flip()
        if event.getKeys(["escape"]):
            abort()
            break
        elif event.getKeys(["up"]):
            level += 1
            if level > len(coherence_levels) -1:
                level = len(coherence_levels) -1
            break

        elif event.getKeys(["down"]):
            level -= 1
            if level < 0:
                level = 0
            break
        elif event.getKeys(["left"]):
            dir_mot = "left"
            break

        elif event.getKeys(["right"]):
            dir_mot = "right"
            break
