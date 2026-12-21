import time
import serial
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from pathlib import Path
from exp_util import get_files
from fit_psyche.psychometric_curve import PsychometricCurve


def get_the_estimates(data):
    cond_labels = data.counterfactual_label.unique()
    param_range = {}
    for cond in cond_labels:
        cond_data = data.loc[
            data.counterfactual_label == cond
        ]
        coherence, prob_correct = np.split(cond_data.groupby("coherence_level").response_correct.mean().reset_index().to_numpy(), 2, 1)
        coherence = coherence.flatten()
        prob_correct = prob_correct.flatten()
        wh = PsychometricCurve(model='wh').fit(coherence, prob_correct)
        true_coh_median = np.median(cond_data.loc[cond_data.response_correct==True].coherence_level.to_numpy())
        true_coh_start = wh.coefs_["mean"]
        true_coh_stop = true_coh_start + ((true_coh_median - true_coh_start) * 1.5)
        param_range[cond] = [true_coh_start, true_coh_stop]


def print_results(data, output_path):
    data.scale_response = data.scale_response * 100
    cond_labels = data.counterfactual_label.unique()
    x = np.linspace(-0.2, 1.2, num=500)
    f, ax = plt.subplots(1, 2, figsize=(10,5))

    boxplot_style = {
        'whiskerprops': {'linewidth': 0.5, 'color': 'gray'},
        'medianprops': {'linewidth': 0.5, 'color': 'purple'},
        'boxprops': {'color': 'gray', 'linewidth': 0.5},
        'capprops': {'color': 'gray', 'linewidth': 0.5}
    }

    colours = ["red", "green"]

    for ix, cond in enumerate(cond_labels):
        ax[ix].set_ylim(-0.1, 1.1)
        ax[ix].set_ylabel("proportion of correct responses")
        ax[ix].set_xlim(0,0.6)
        ax[ix].set_xlabel("coherence [proportion of target dots]")
        ax[ix].set_xticks(np.linspace(0.0, 0.6, num=7))

        cond_data = data.loc[
            data.counterfactual_label == cond
        ]
        coherence, prob_correct = np.split(cond_data.groupby("coherence_level").response_correct.mean().reset_index().to_numpy(), 2, 1)
        coherence = coherence.flatten()
        prob_correct = prob_correct.flatten()
        wh = PsychometricCurve(model='wh').fit(coherence, prob_correct)
        curve = wh.predict(x)
        ax[ix].plot(x, curve, label=f"Curve fit", c=colours[ix])
        ax[ix].scatter(coherence, prob_correct, c=colours[ix], edgecolors="black", alpha=0.5, label=f"Data")
        ax[ix].axvline(np.extract(curve >= 0.5, x)[0], c="black", lw=0.5, linestyle=(0, (5, 10)), ymax=0.5, label="Mean")
        condition_extract = (x >= wh.coefs_["mean"] - wh.coefs_["var"]) & (x <= wh.coefs_["mean"] + wh.coefs_["var"])
        ax[ix].fill_between(
            x=np.extract(condition_extract, x),
            y1=np.extract(condition_extract, curve),
            y2=np.extract(condition_extract, np.zeros(curve.shape)-0.2),
            lw=0,
            color=colours[ix],
            alpha=0.1,
            label="Variance"
        )
        print(cond, wh.coefs_)
        

        ax2 = ax[ix].twinx()
        ax2.set_ylim(-10, 110)
        ax2.set_ylabel("confidence [%]")

        for coh in cond_data.coherence_level.unique():
            resp = cond_data.loc[
                (cond_data.response_correct==True) &
                (cond_data.coherence_level== coh)
            ].scale_response.to_numpy()

            ax2.boxplot(resp, positions=[coh], widths=0.01, showfliers=False, manage_ticks=False, **boxplot_style)

        coh, mean_conf = np.split(cond_data.loc[cond_data.response_correct==True].groupby(["coherence_level"]).scale_response.mean().reset_index().to_numpy(),2, 1)
        coh = coh.flatten()
        mean_conf = mean_conf.flatten()

        ax2.plot(coh, mean_conf, lw=2, alpha=0.5, c="orange")

        true_coh_median = np.median(cond_data.loc[cond_data.response_correct==True].coherence_level.to_numpy())
        true_coh_start = wh.coefs_["mean"]
        true_coh_stop = true_coh_start + ((true_coh_median - true_coh_start) * 1.5)
        ymin=np.extract(x >= true_coh_median, curve)[0]
        ax[ix].plot([true_coh_median, true_coh_median], [np.extract(x >= true_coh_median, curve)[0], 2], lw=2, linestyle="dotted", c="black", label="median coherece")
        condition_extract = (x >= true_coh_start) & (x <= true_coh_stop)
        ax[ix].fill_between(
            x=np.extract(condition_extract, x),
            y1=np.extract(condition_extract, np.ones(curve.shape)+1),
            y2=np.extract(condition_extract, curve),
            lw=0,
            color="black",
            alpha=0.1,
            label="Sampling range"
        )
        
        ax[ix].legend(loc=4, fontsize="xx-small")
        ax[ix].set_title(f"Counterfactual evidence level: {cond}")

        custom_lines = [
            Line2D([0], [0], color="orange", lw=2, alpha=0.5, label="Mean confidence"),
            Line2D([0], [0], color="purple", lw=0.5, label="Median confidence"),
        ]

        ax2.legend(handles=custom_lines, loc=8, fontsize="xx-small")

    f.suptitle(f"{data.subject.unique()[0]}, block: {data.block.unique()[0]}")
    plt.tight_layout()
    plt.savefig(output_path)

class SerialPortTriggers():
    def __init__(self, duration=0.001, port="COM5", fake=False, trigger_range=[0,127]):
        self.duration = duration
        self.port = port
        self.fake = fake
        self.range = trigger_range
        if self.fake:
            self.serial_port_connection = None
        else:
            self.serial_port_connection = serial.Serial(self.port, 19200, timeout=1)

    def write(self, value):
        check = [
            value >= self.range[0],
            value <= self.range[1],
            isinstance(value, int)
        ]
        if all(check):
            if self.fake:
                print(value)
            else:
                value_to_write = chr(value).encode()
                self.serial_port_connection.write(value_to_write)
        else:
            raise Warning(f"Trigger Value {value} is outside of the permitted range.")

    def trigger(self, trigger_value):
            self.write(0)
            self.write(trigger_value)
            time.sleep(self.duration)
            self.write(0)
            return True


