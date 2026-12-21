import u3
import stim
import dots_util
import numpy as np
import pandas as pd
import matplotlib.pylab as plt
from staircase import N_up_M_down
from csv import DictWriter
from os import sep
from pathlib import Path
from datetime import datetime
from itertools import cycle, product
from psychopy import gui
from psychopy import core
from psychopy import event
from psychopy import visual
from psychopy import monitors
from exp_util import generate_random_array, save_dict_as_json, update_json_file, load_json, get_max, get_last_file, scale_range_func, print_psychometric_curves, print_estimates, get_estimates, SerialPortTriggers



timestamp = str(datetime.timestamp(datetime.now()))


def abort():
    win.close()
    core.quit()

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
current_path = Path.cwd()
data_path = current_path.joinpath("data")
subject_path = data_path.joinpath(subject)


calibration_file = get_last_file(subject_path, ext="*.json", string="calibration", ret_path=True)

calibration = load_json(calibration_file)

# prompt
subj_settings = {
    "exp_name": calibration["exp_name"],
    "subject": subject,
    "gender (m/f/o)": calibration["gender (m/f/o)"],
    "age": calibration["age"],
    "block": "training",
    "monitor": calibration["monitor"],
    "settings": "experiment_settings.json",
    "monitor_settings": "monitor_settings.json",
    "fake_mode": False
}

prompt = gui.DlgFromDict(
    dictionary=subj_settings, 
    title="Experiment Training"
)

fake = subj_settings["fake_mode"]

# load exp settings
exp_settings = load_json(subj_settings["settings"])
port = exp_settings["com_port"]

if fake:
    ### FAKE LABJACK ###
    d = fake_labjack(output=0.2)

    spt = SerialPortTriggers(
        duration=0.005, port=port,
        fake=fake, trigger_range=[0,127]
    )
else:
    ### LABJACK SETUP ###
    d = u3.U3()
    d.configU3()
    d.getCalibrationData()
    d.configIO(FIOAnalog=3)
    ### LABJACK SETUP ###

    spt = SerialPortTriggers(
        duration=0.005, port=port,
        fake=fake, trigger_range=[0,127]
    )

# monitor setup
monitor_settings = load_json(subj_settings["monitor_settings"])
monitor_settings = monitor_settings[subj_settings["monitor"]]
w_px, h_px, w_cm, h_cm, d_cm = monitor_settings
mon = monitors.Monitor(subj_settings["monitor"])
mon.setWidth(w_cm)
mon.setDistance(d_cm)
mon.setSizePix((w_px, h_px))

# exp settings
dot_speed = exp_settings["dot_speed"]
dot_life = exp_settings["dot_life"]
n_sets = exp_settings["n_sets"]
n_dots = exp_settings["n_dots"]
radius = exp_settings["aperture_radius"]
background_color = exp_settings["background_color"]
fix_size = exp_settings["fixation_size"]
n_trials = exp_settings["n_training_trials"] # TRAINING TRIALS
coherence_levels = exp_settings["coherence_levels"]
response_duration = exp_settings["resp_dur"]
dots_settings = exp_settings["dots_duration"]
dot_size = exp_settings["dot_size"]
break_dist = exp_settings["training_break_n"]
break_time = exp_settings["training_break_s"]
feedback_n = exp_settings["training_trials_feedback_n"]
N = exp_settings["N"]
M = exp_settings["M"]

exp_name = subj_settings["exp_name"]
block = subj_settings["block"]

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
n_frames = int(framerate * dots_settings)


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

text_str = ["direction of the dots"]
text_pos = [(-22, 14)]
text_stim = stim.labels(
    win, text_str, text_pos
)
text_stim[0].height = 0.4
text_stim[0].color = "#505050"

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

scale_boundaries = calibration["scale_boundaries"]

# STIMULI
# scales positioning
offset = 3
width = 2
height = 13

scale = stim.scales_LR(win, width, height, offset)

# arrows
arrows_img = "img/arrow_white.png"
arrows_pos = [(-6, 0), (6, 0)]
arrows_ori = [180.0, 0.0]

arrows_stim = stim.arrows(
    win, arrows_img, arrows_pos, arrows_ori
)

[i.setOpacity(0.75) for i in arrows_stim]

# labels
label_colours = ["#800000", "#008000"]
label_str = ["0%", "100%"]
label_pos = [(0, -6.5), (0, 6.5)]
label_stim = stim.labels(
    win, label_str, label_pos
)
[label_stim[i].setColor(c) for i, c in enumerate(label_colours)]

# fixation point
fix_parts = stim.fixation_point(win, fix_size)

# info
info_text = stim.text(win, "TRIAL ORDER RANDOMISATION")
info_text.draw()
win.flip()

feedback = stim.text(win, "")
feedback.pos = (0, 3)
feedback.height = 2

# break 
break_text = stim.text(win, "")
break_text.pos = (0, 3)
break_text.height = 2
break_text.setColor("#5d5d5d")

# generate randomised trial order
conds = {i: v for i, v in enumerate(list(product(["left", "right"],["low", "high"])))} # direction , counterfactuals
trial_order = generate_random_array(4, n_trials // 4)


# label to value mapping
counterfactuals = {
    "low": 0.05,
    "high": 0.15
}

directions = {
    "left": 180.0,
    "right": 0.0
}

gripper_mapping = {
    0: "left",
    1: "right"
}

dir_list = np.array([0.0, 180.0])

# for data containers
exp_data_fields = [
    "subject", "gender (m/f/o)", "age", "block" , "trial_number", "dots_direction", "dots_direction_label",
    "scale_orientation", "response_key", "response_correct", "counterfactual_strength", 
    "counterfactual_label", "step", "coherence_level", "scale_response", "rt" , "exp_timing_trial_prep_start", 
    "exp_timing_stim_start", "exp_timing_stim_stop", "exp_timing_scale_start", "exp_timing_scale_stop", "feedback", "trial_trigger"
]


beh_output_file = Path(subject_path, f"{exp_name}_{subject}_block-{str(block).zfill(3)}_{timestamp}.csv")


with open(beh_output_file, "a", newline="") as f:
    writer = DictWriter(f, fieldnames=exp_data_fields)
    writer.writeheader()

response_data = [
    "raw_r", "raw_l", "prc_max_r", "prc_max_l", "time", "scale_response", "scale_response_time"
]

# JSON for the gripper response
continuous_output = {}
jsonpath = Path(subject_path, f"{exp_name}_{subject}_block-{str(block).zfill(3)}_{timestamp}.json")
save_dict_as_json(jsonpath, continuous_output)

# initialise the staircase

experimental_staircase = N_up_M_down(
    N, M, len(coherence_levels), names_staircases=["low", "high"]
)

step_start = {
    "low": 8,
    "high": 6
}

for i in experimental_staircase.settings["names_staircases"]:
    experimental_staircase.set_steps(step_start[i], i)


### EXPERIMENT STARTS ###
info_text = stim.text(win, "PRESS SPACE TO CONTINUE")
info_text.draw()
win.flip()
event.waitKeys(keyList=["space"])

core.wait(4)

feedback_show = True 

for trial_ix, condition in enumerate(trial_order):
    stim.draw(fix_parts)
    trial_prep_start = win.flip()

    trial_prep_wait = core.StaticPeriod()
    trial_prep_wait.start(np.random.uniform(0.25, 0.5))

    trial_direction, trial_counterfactual = conds[condition]

    step = experimental_staircase.step_tracker[trial_counterfactual]
    signal_coherence = coherence_levels[step]
    signal_direction = directions[trial_direction]
    counterfactual_coherence = counterfactuals[trial_counterfactual]
    counterfactual_direction = dir_list[[i != signal_direction for i in dir_list]].tolist()

    settings = {
        "signal": [signal_coherence, signal_direction, dot_frame_displacement],
        "counterfactual": [counterfactual_coherence, counterfactual_direction, dot_frame_displacement],
        "noise": [1 - signal_coherence, 0.0, dot_frame_displacement]
    }

    positions = dots_util.generate_interleaved_trial(
        n_dots, radius, dot_life, n_frames, n_sets, settings
    )

    trial_prep_wait.complete()
    # dot_start_trigger
    spt.trigger(int(condition+10))
    # dots
    stim_start = core.getTime()
    for frame_ix, frame in enumerate(positions):
        dots_stim.xys = frame
        dots_stim.draw()
        stim.draw(fix_parts)
        if frame_ix == 0:
            stim_start = win.flip()
        else:
            win.flip()
        if event.getKeys(["escape"]):
            abort()
    stim.draw(fix_parts)
    
    stim_stop = win.flip()

    # scale response delay
    post_stimulus_wait = core.StaticPeriod()
    post_stimulus_wait.start(0.25) # or randomised

    scale_direction = np.random.choice([0, 1])

    if scale_direction == 1:
        label_pos_tr = label_pos[::-1]
    else:
        label_pos_tr = label_pos
    
    post_stimulus_wait.complete()

    # response data
    data = {
        i: [] for i in range(2)
    }
    time = []
    scale_val = {
        i: [] for i in range(2)
    }
    scale_response = []
    scale_response_time = []
    voltage = {
        i: [] for i in range(2)
    }
    side = []

    # response onset
    trial_start = core.getTime()
    # scale_trigger
    spt.trigger(int(condition+30))
    while True:
        raw_data = {
        0: d.getAIN(0),
        1: d.getAIN(2)
        }

        prc_max = {
            i: (raw_data[i] - baseline[i]) / max_grip_100[i] for i in range(2)
        }
        scale_range = {
            i: scale_range_func(prc_max[i], scale_boundaries[str(i)][0], scale_boundaries[str(i)][1]) for i in range(2)
        }
        for c in range(2):
            voltage[c].append(raw_data[c])
            data[c].append(prc_max[c])
            scale_val[c].append(scale_range[c])
        time.append(core.getTime() - trial_start)

        thr_bool = [prc_max[c] > scale_boundaries[str(c)][0] for c in [0, 1]]
        
        if any(thr_bool):
            side.append(thr_bool.index(True))

        if len(side) > 0:
            sign_ = np.array([-1, 1])[side[0]]
            scale_mpl = scale_range[side[0]]

            scale_response.append(scale_mpl)
            scale_response_time.append(time[-1])

            bar_height = scale_range[side[0]]  * height
            scale[2].setOpacity(1.0)
            scale[2].pos = [sign_ * offset, -height/2]

            scale[3].setOpacity(1.0)
            scale[3].pos = [sign_ * offset, -height/2]
            scale[3].size = [2.0, bar_height]
        else:
            scale[2].setOpacity(0.0)
            scale[3].setOpacity(0.0)
        
        [p.setPos(label_pos_tr[ix]) for ix, p in enumerate(label_stim)]

        stim.draw(label_stim)
        stim.draw(arrows_stim)
        stim.draw(scale)
        win.flip()

        time_check = [len(scale_val[c]) >= int(response_duration * framerate) for c in [0, 1]]
        if any(time_check):
            scale_stop = core.getTime()
            break

        if event.getKeys(keyList=["="], timeStamped=False):
            break
        elif event.getKeys(keyList=["escape"], timeStamped=False):
            abort()
        try:
            response = gripper_mapping[side[0]]
            correct = trial_direction == response
        except:
            response = None
            correct = None
        
        try:
            RT = scale_response_time[0]
        except:
            RT = 999.0

        try:
            if scale_direction == 1:
                scale_response = (1 - np.array(scale_response)).tolist()
                scale_value = np.mean(scale_response[-5])
            else:
                scale_value = np.mean(scale_response[-5])
        except:
            scale_value = None

    # iti_trigger
    spt.trigger(int(condition+50))
    
    while True:
        raw_data = {
            0: d.getAIN(0),
            1: d.getAIN(2)
        }
        prc_max = {
            0: (raw_data[0] - baseline[0]) / max_grip_100[0],
            1: (raw_data[1] - baseline[1]) / max_grip_100[1]
        }
        thr_bool = [prc_max[c] > scale_boundaries[str(c)][0] for c in [0, 1]]

        if any(thr_bool):
            stim.feedback_update(correct, feedback)
            text_text = "Release the grip"
            info_text.text = text_text
            info_text.pos = (0,0)
            info_text.height = 2
            if trial_ix <= feedback_n:
                stim.draw([info_text, feedback])
            else:
                stim.draw([info_text])
            win.flip()
            
        else:
            stim.feedback_update(correct, feedback)
            if trial_ix < feedback_n:
                feedback_show = True
                stim.draw([feedback])
            else:
                feedback_show = False
            win.flip()

            post_response_wait = core.StaticPeriod()
            post_response_wait.start(2.4)

            # staircase procedure
            if correct == None:
                stair_correct = False
            else:
                stair_correct = correct
            experimental_staircase.response(stair_correct, trial_counterfactual, return_step=False)
        

            # data saving
            exp_data = {
                "subject": subject, 
                "gender (m/f/o)": subj_settings["gender (m/f/o)"], 
                "age": subj_settings["age"], 
                "block": subj_settings["block"], 
                "trial_number": trial_ix, 
                "dots_direction": signal_direction,
                "dots_direction_label": trial_direction,
                "scale_orientation": scale_direction, 
                "response_key": response, 
                "response_correct": correct, 
                "counterfactual_strength": counterfactual_coherence, 
                "counterfactual_label": trial_counterfactual, 
                "step": step, 
                "coherence_level": signal_coherence, 
                "scale_response": scale_value, 
                "rt": RT, 
                "exp_timing_trial_prep_start": trial_prep_start, 
                "exp_timing_stim_start": stim_start, 
                "exp_timing_stim_stop": stim_stop, 
                "exp_timing_scale_start": time[0], 
                "exp_timing_scale_stop": scale_stop,
                "feedback": feedback_show,
                "trial_trigger": int(condition+10)
            }

            with open(beh_output_file, "a", newline="") as f:
                writer = DictWriter(f, fieldnames=exp_data_fields)
                writer.writerow(exp_data)

            try:
                if scale_direction == 1:
                    scr = (100 - np.array(scale_response)).tolist()
                else:
                    scr = scale_response
            except:
                scr = []

            trial_output = {
                "-".join([str(trial_ix), "L", "raw_data"]): voltage[0],
                "-".join([str(trial_ix), "R", "raw_data"]): voltage[1],
                "-".join([str(trial_ix), "L", "prc_max"]): data[0],
                "-".join([str(trial_ix), "R", "prc_max"]): data[1],
                "-".join([str(trial_ix), "L", "scale_response"]): scale_val[0],
                "-".join([str(trial_ix), "R", "scale_response"]): scale_val[1],
                "-".join([str(trial_ix), "confidence"]): scr,
                "-".join([str(trial_ix), "confidence_time"]): scale_response_time,
                "-".join([str(trial_ix), "time"]): time
            }
            update_json_file(jsonpath, trial_output)

            # printout of trial info
            trial_summary = [
                f"trial:{trial_ix+1}/{n_trials} c:{condition} {trial_direction} |",
                f"signal:{round(signal_coherence*100, 2)}% | counterf:{round(counterfactual_coherence*100, 2)}% |",
                f"response: {response} correct: {correct} RT:{round(RT, 3)}, scale value:{scale_value}"
            ]
            

            print(
                " ".join(trial_summary)
            )

            post_response_wait.complete()
            break
        
        if event.getKeys(keyList=["="], timeStamped=False):
            break
        elif event.getKeys(keyList=["escape"], timeStamped=False):
            abort()

    if (trial_ix % break_dist == 0) and (trial_ix > 0):
        for sec in range(break_time):
            break_text.text = f"{trial_ix//break_dist}/{n_trials//break_dist} BREAK OVER IN\n{break_time-sec}\nSECONDS"
            break_text.draw()
            win.flip()
            core.wait(1)
            if event.getKeys(keyList=["escape"], timeStamped=False):
                abort()

        stim.draw(fix_parts)
        win.flip()
        core.wait(1)

    if trial_ix == feedback_n:
        break_text.text = f"BREAK\npress SPACE to continue"
        break_text.draw()
        win.flip()
        event.waitKeys(keyList=["space"])
        stim.draw(fix_parts)
        win.flip()
        core.wait(3)


for stcs in experimental_staircase.settings["names_staircases"]:
    prefix = Path(subject_path, f"{exp_name}_{subject}_block-{str(block).zfill(3)}_{timestamp}-")
    experimental_staircase.print_staircase_history(stcs, prefix=str(prefix))

ps_curve_output = beh_output_file.parent.joinpath(f"{beh_output_file.stem}_response_curve.png")
print_psychometric_curves(beh_output_file, ps_curve_output)

data = pd.read_csv(file)
data = data.loc[data.feedback == False]
estimates_output = beh_output_file.parent.joinpath(f"{beh_output_file.stem}_estimates.png")
print_the_estimates(data, estimates_output)
estimates = get_estimates(data)

update_json_file(
    calibration_file,
    {"estimates": estimates}
)

abort()




    