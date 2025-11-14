import u3
import stim
import dots_util
import numpy as np
from copy import copy
from os import sep
from pathlib import Path
from exp_util import load_json, save_dict_as_json, update_json_file, get_last_file, get_max, scale_range_func
from datetime import datetime
from itertools import cycle
from psychopy import gui
from psychopy import core
from psychopy import event
from psychopy import visual
from psychopy import monitors


### LABJACK SETUP ###
d = u3.U3()
d.configU3()
d.getCalibrationData()
d.configIO(FIOAnalog=3)
### LABJACK SETUP ###

def abort():
    win.close()
    core.quit()

current_path = Path.cwd()

# subject prompt
sub_prompt = {
    "subject": "sub-666"
}

prompt = gui.DlgFromDict(
    dictionary=sub_prompt, 
    title="SUBJECT"
)

# fetching the calibration
subject = sub_prompt["subject"]

data_path = current_path.joinpath("data")
subject_path = data_path.joinpath(subject)

calibration_file = get_last_file(subject_path, ext="*.json", string="calibration", ret_path=True)

calibration = load_json(calibration_file)

# subject settings
subj_settings = {
    "subject": subject,
    "exp_name": "counterfactual_staircase",
    "gender (m/f/o)": "o",
    "age": 0,
    "monitor": calibration["monitor"],
    "settings": "experiment_settings.json",
    "monitor_settings": "monitor_settings.json"
}

prompt = gui.DlgFromDict(
    dictionary=subj_settings, 
    title="Scale Training"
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
background_color = exp_settings["background_color"]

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

# calibration calculation

baseline = {
    0: np.mean(calibration["calib_baseline_data_0_1"]),
    1: np.mean(calibration["calib_baseline_data_2_9"])
}

max_grip_data = {
    0: np.array(calibration["calib_max_data_0_1"]),
    1: np.array(calibration["calib_max_data_2_9"]),
    "0_bool": np.array(calibration["calib_max_data_0_1_bool"]),
    "1_bool": np.array(calibration["calib_max_data_2_9_bool"])
}

max_grip_100 = {
    i: get_max(max_grip_data[i] - baseline[i], max_grip_data[f"{i}_bool"]) for i in range(2)
}

# scales positioning
offset = 3
width = 2
height = 13

scale = stim.scales_LR(win, width, height, offset)

target_bar = copy(scale[2])
target_bar.color = "red"

trial_settings = load_json(
    Path(current_path, "experiment_settings.json")
)

resp_dur = trial_settings["resp_dur"]

thr_adj = "W + top\n" \
"A + bottom          D - bottom\n" \
"S - top"

adj = stim.text(win, thr_adj)
thr = stim.text(win, "")
thr.pos = (17, 13)

side_text = "L"
side_label = 0
side = stim.text(win, side_text)
side.pos = (0, 10)
side.height = 2

info = stim.text(win, "")
info.pos = (0, -10)

# labels
label_colours = ["#800000", "#008000"]
label_str = ["0%", "100%"]
label_pos = [(0, -6.5), (0, 6.5)]
label_stim = stim.labels(
    win, label_str, label_pos
)
[label_stim[i].setColor(c) for i, c in enumerate(label_colours)]

# target settings
target_positions = [0.05, 0.10, 0.20, 0.30, 0.70, 0.80, 0.90, 0.95]
counter = 0
target_pos = np.random.choice(target_positions)
target_on = False


scale_boundaries = { # expressed in % of max grip
    i: [0.05, 0.3] for i in range(2)
}

while True:
    counter += 1

    raw_data = {
        0: d.getAIN(0),
        1: d.getAIN(2)
    }

    prc_max = {
        i: (raw_data[i] - baseline[i]) / max_grip_100[i] for i in range(2)
    }

    scale_range = {
        i: scale_range_func(prc_max[i], scale_boundaries[i][0], scale_boundaries[i][1]) for i in range(2)
    }



    for c in [0,1]: # controller
        if scale_boundaries[side_label][c] >= 1.0:
            scale_boundaries[side_label][c] = 1.0
        elif scale_boundaries[side_label][c] <= 0.0:
            scale_boundaries[side_label][c] = 0.0
    
    thr_bool = [prc_max[c] > scale_boundaries[c][0] for c in [0, 1]]

    if thr_bool[side_label]:
        sign_ = np.array([-1, 1])[side_label]
        bar_height = scale_range[side_label]  * height

        scale[2].setOpacity(1.0)
        scale[2].pos = [sign_ * offset, -height/2]

        scale[3].setOpacity(1.0)
        scale[3].pos = [sign_ * offset, -height/2]
        scale[3].size = [2.0, bar_height]

    else:
        scale[2].setOpacity(0.0)
        scale[3].setOpacity(0.0)

    
    thr_levels = f"bottom range: {round(scale_boundaries[side_label][0], 3)}% MG\ntop boundary: {round(scale_boundaries[side_label][1], 3)}% MG"
    thr.text = thr_levels
    side.text = side_text
    info.text = f"mV_0:{round(raw_data[0], 4)} mV_1:{round(raw_data[1], 4)}\nScale L:{round(scale_range[0], 4)} Scale R:{round(scale_range[1], 4)}"
    stim.draw([adj, thr, side, info])
    stim.draw(scale)

    if target_on:
        if counter < int(resp_dur * framerate):
            sign_t = np.array([-1, 1])[side_label]
            target_bar.pos = [sign_t * offset, height * target_pos - height/2]
            stim.draw([target_bar, *label_stim])
        elif counter == int(resp_dur * framerate):
            target_pos = np.random.choice(target_positions)
            pos_order = np.random.choice([0, 1]).astype(bool)

            if pos_order:
                label_temp_pos = label_pos

            else:
                label_temp_pos = label_pos[::-1]

            [i.setPos(label_temp_pos[ix]) for ix, i in enumerate(label_stim)]


        elif counter > 2 * int(resp_dur * framerate):
            counter = 0


    win.flip()

    if event.getKeys(keyList=["w"], timeStamped=False):
        scale_boundaries[side_label][1] += 0.025
    elif event.getKeys(keyList=["s"], timeStamped=False):
        scale_boundaries[side_label][1] -= 0.025
    elif event.getKeys(keyList=["a"], timeStamped=False):
        scale_boundaries[side_label][0] += 0.025
    elif event.getKeys(keyList=["d"], timeStamped=False):
        scale_boundaries[side_label][0] -= 0.025
    elif event.getKeys(keyList=["l"], timeStamped=False):
        side_label = 0
        side_text = "L"
    elif event.getKeys(keyList=["r"], timeStamped=False):
        side_label = 1
        side_text = "R"
    elif event.getKeys(keyList=["t"], timeStamped=False):
        target_on = not target_on
    elif event.getKeys(keyList=["escape"], timeStamped=False):
        break


update_json_file(
    calibration_file,
    {"scale_boundaries": scale_boundaries}
)

abort()


