import time
import json
import serial
import numpy as np
import pandas as pd
import matplotlib.pylab as plt
from pathlib import Path
from scipy.stats import mode
from scipy.stats import norm


class fake_labjack():
    def __init__(self, output=0.02):
        self.output = output
        pass

    def getAIN(self, value):
        return self.output


def generate_random_array(block_length, block_count):
    for blocks in range(0, block_count):
        nums = np.arange(block_length)
        np.random.shuffle(nums)
        try:
            if nums[0] == randoms_array[-1]:
                nums[0], nums[-1] = nums[-1], nums[0]
        except NameError:
            randoms_array = []
        randoms_array.extend(nums)
    return randoms_array


def is_valid(arr, N):
    """Check if the array has no N consecutive same elements."""
    for i in range(len(arr) - N + 1):
        if len(set(arr[i:i+N])) == 1:
            return False
    return True



def load_json(json_path):
    with open(json_path) as json_file:
        data = json.load(json_file)
    return data


def save_dict_as_json(file_path, dictionary):
    """Saves a dictionary as a JSON file."""
    try:
        with open(file_path, 'w', encoding='utf-8') as json_file:
            json.dump(dictionary, json_file, indent=4, ensure_ascii=False)
    except Exception as e:
        print(f"Error saving dictionary: {e}")


def update_json_file(file_path, update_dict):
    """Updates an existing JSON file with a dictionary. Replaces values of existing keys."""
    try:
        with open(file_path, 'r', encoding='utf-8') as json_file:
            data = json.load(json_file)
        
        data.update(update_dict)
        
        with open(file_path, 'w', encoding='utf-8') as json_file:
            json.dump(data, json_file, indent=4, ensure_ascii=False)
    except Exception as e:
        print(f"Error updating dictionary: {e}")


def plot_staircase_results(output_df, file_path):
    plt.ioff()
    f, ax = plt.subplots(2, 1, figsize=[12, 9])
    for ix, trial_type in enumerate(output_df.opposite_label.unique()):
        data_ = output_df.loc[output_df.opposite_label == trial_type].reset_index(drop=True)
        cf_value = np.min(data_.opposite_strenght.unique())
        ax[ix].set_title(f"Counterfactual evidence: {trial_type}")
        ax[ix].plot([0, data_.index.max()], [cf_value, cf_value], lw=1, c="#55505C")
        ax[ix].scatter(data_.index, np.repeat(cf_value, data_.index.shape[0]), c="#55505C", label="Counterfactual Evidence", s=3)
        ax[ix].fill_between(data_.index, cf_value, 0, color="#55505C", alpha=0.1, lw=0)

        ax[ix].plot(data_.index, data_.signal_prop + cf_value, c="#7FC6A4")
        ax[ix].scatter(data_.index, data_.signal_prop + cf_value, c="#7FC6A4", label="Evidence")
        error_bool = ~data_.response_correct.to_numpy()
        ax[ix].scatter(data_.index.to_numpy()[error_bool], data_.signal_prop[error_bool] + cf_value, c="red", label="Errors", zorder=999)

        ax[ix].fill_between(data_.index, data_.signal_prop + cf_value, 1, color="#FAF33E", alpha=0.1, lw=0, label="Noise")
        ax[ix].fill_between(data_.index, data_.signal_prop + cf_value, cf_value, color="#7FC6A4", alpha=0.2, lw=0)
        ax[ix].set_xlabel("trial")
        ax[ix].set_ylabel("signal dot proportion")
        ax[ix].set_ylim(0.0, 1.0)

        ax2 = ax[ix].twinx()
        ax2.plot(data_.index, data_.scale_response, c="dodgerblue")
        ax2.scatter(data_.index, data_.scale_response, c="dodgerblue")
        ax2.set_ylim(-5, 105)
        ax2.set_ylabel("Confidence rating", color="dodgerblue")

    ax[0].legend(fontsize="x-small", loc=3)
    plt.savefig(file_path, transparent=False)
    plt.close("all")

    return file_path


def check_many(multiple, target, func=None):
    """
    Check for the presence of strings in a target string.

    Parameters
    ----------
    multiple : list
        List of strings to be found in the target string.
    target : str
        The target string in which to search for the specified strings.
    func : str
        Specifies the search mode: "all" to check if all strings are present, or "any" to check if
        any string is present.

    Notes
    -----
    - This function works well with `if` statements in list comprehensions.
    """

    func_dict = {
        "all": all, "any": any
    }
    if func in func_dict:
        use_func = func_dict[func]
    else:
        raise ValueError("pick function 'all' or 'any'")
    check_ = []
    for i in multiple:
        check_.append(i in target)
    return use_func(check_)


def get_files(target_path, suffix, strings=(""), prefix=None, check="all", depth="all"):
    """
    Return a list of files with a specific extension, prefix, and name containing specific strings.

    Searches either all files in the target directory or within a specified directory.

    Parameters
    ----------
    target_path : str or pathlib.Path or os.Path
        The most shallow searched directory.
    suffix : str
        File extension in "\*.ext" format.
    strings : list of str
        List of strings to search for in the file name.
    prefix : str
        Limits the output list to file names starting with this prefix.
    check : str
        Specifies the search mode: "all" to check if all strings are present, or "any" to check if
        any string is present.
    depth : str
        Specifies the depth of the search: "all" for recursive search, "one" for shallow search.

    Returns
    -------
    subdirs : list
        List of pathlib.Path objects representing the found files.
    """

    path = Path(target_path)
    files = []
    if depth == "all":
        files = [file for file in path.rglob(suffix)
                 if file.is_file() and file.suffix == suffix[1:] and
                 check_many(strings, file.name, check)]
    elif depth == "one":
        files = [file for file in path.iterdir()
                 if file.is_file() and file.suffix == suffix[1:] and
                 check_many(strings, file.name, check)]

    if isinstance(prefix, str):
        files = [file for file in files if file.name.startswith(prefix)]
    files.sort(key=lambda x: x.name)
    return files


def get_directories(target_path, strings=(""), check="all", depth="all"):
    """
    Return a list of directories in the path (or all subdirectories) containing specified strings.

    Parameters
    ----------
    target_path : str or pathlib.Path or os.Path
        The most shallow searched directory.
    depth : str
        Specifies the depth of the search: "all" for recursive search, "one" for shallow search.

    Returns
    -------
    subdirs : list
        List of pathlib.Path objects representing the found directories.
    """

    path = Path(target_path)
    subdirs = []
    if depth == "all":
        subdirs = [subdir for subdir in path.glob("**/")
                   if subdir.is_dir() and check_many(strings, str(subdir), check)]
    elif depth == "one":
        subdirs = [subdir for subdir in path.iterdir()
                   if subdir.is_dir() and check_many(strings, str(subdir), check)]
    # pylint: disable=unnecessary-lambda
    subdirs.sort(key=lambda x: str(x))
    return subdirs


def make_directory(root_path, extended_dir):
    """
    Create a directory along with intermediate directories.

    Parameters
    ----------
    root_path : str or pathlib.Path or os.Path
        The root directory.
    extended_dir : str or list
        Directory or directories to create within `root_path`.

    Returns
    -------
    root_path : str or pathlib.Path or os.Path
        The updated root directory.
    """

    root_path = Path(root_path)
    if isinstance(extended_dir, list):
        root_path = root_path.joinpath(*extended_dir)
    else:
        root_path = root_path.joinpath(extended_dir)

    root_path.mkdir(parents=True, exist_ok=True)
    return root_path

def get_max(max_data, max_bool, no_block=999):
    blocks = np.unique(max_bool)
    blocks = blocks[blocks != no_block]
    block_maps = [max_bool == i for i in blocks]
    block_data = [max_data[i] for i in block_maps]
    max_0_100 = np.mean(np.sort([np.max(i) for i in block_data])[-3:])
    return max_0_100


def get_median(max_data, max_bool, no_block=999):
    blocks = np.unique(max_bool)
    blocks = blocks[blocks != no_block]
    block_maps = [max_bool == i for i in blocks]
    block_data = [max_data[i] for i in block_maps]
    max_0_100 = np.mean(np.sort([np.median(i) for i in block_data])[-3:])
    return max_0_100


def get_last_file(subject_path, ext="*.csv", string="block", ret_path=False):
    last_file = get_files(subject_path, ext, strings=[string])[-1]
    if ret_path:
        return last_file
    else:
        try:
            last_block = int(last_file.stem.split("_")[-2].split("-")[-1])
            return last_block
        except:
            return 0


def scale_range_func(value, lower_boundary, upper_boundary):
    scale = (value - lower_boundary) / (upper_boundary - lower_boundary)
    if scale > 1:
        scale = 1
    elif scale < 0:
        scale = 0
    return scale


def find_nearest(array, value):
    array = np.asarray(array)
    idx = (np.abs(array - value)).argmin()
    return array[idx]


def generate_trials(loc, scale, steps, num):
    gen = np.random.normal(loc, scale, num)
    return [round(find_nearest(steps, i,), 2) for i in gen]

def generate_trials_est(coherence_list, steps, num):
    pass


def get_estimates(data):
    steps = data.coherence_level.unique()
    cond_labels = data.counterfactual_label.unique()
    
    output = {}

    for ix, cond in enumerate(cond_labels):
        cond_data = data.loc[
            data.counterfactual_label == cond
        ]
        coherence, prob_correct = np.split(cond_data.groupby("coherence_level").response_correct.mean().reset_index().to_numpy(), 2, 1)
        coherence = coherence.flatten()
        prob_correct = prob_correct.flatten()

        wh = PsychometricCurve(model='wh', guess_rate_lims=[0.000000, 0.000001]).fit(coherence, prob_correct)

        coherence_median = np.median(cond_data.loc[cond_data.response_correct==True].coherence_level.to_numpy())

        coherence_sigmoid_mean = steps[np.argmin(np.abs(steps - wh.coefs_["mean"]))]
        
        coherence_outer = np.percentile(cond_data.loc[cond_data.response_correct==True].coherence_level.to_numpy(), 90)

        coherence_split_distance = coherence_median - (coherence_median - coherence_sigmoid_mean)/2

        coherence_split = steps[np.argmin(np.abs(steps - coherence_split_distance))]

        all_good = coherence_sigmoid_mean < coherence_split < coherence_median < coherence_outer

        if not all_good:
            coherence_split = steps[np.argmax(steps < coherence_sigmoid_mean)]
        
        print(cond, coherence_sigmoid_mean, coherence_split, coherence_median, coherence_outer, all_good)


        output[cond] = [coherence_sigmoid_mean, coherence_split, coherence_median, coherence_outer]

    return output


def print_psychometric_curves(file, output_path):
    data = pd.read_csv(file)
    data = data.loc[data.feedback == False]

    f, ax = plt.subplots(1, 2, figsize=(10, 5))

    subset_count = data.groupby(["coherence_level", "counterfactual_label"]).response_correct.count()
    subset_mean = data.groupby(["coherence_level", "counterfactual_label"]).response_correct.mean()
    subsec_conf = data.groupby(["coherence_level", "counterfactual_label"]).scale_response.mean()

    subset = pd.concat([subset_count, subset_mean, subsec_conf], axis=1).reset_index()
    subset.columns = ["coherence_level", "counterfactual_label", "amount", "prop", "confidence"]
    
    secax = ax[0].twinx()
    secax.set_ylabel("Mean confidence scale response")
    color_cond = ["red", "blue"]
    for ix, i in enumerate(["high", "low"]):
        ss = subset.loc[
            (subset.counterfactual_label == i)
        ]
        
        ax[0].scatter(
            ss.coherence_level.to_numpy(),
            ss.prop,
            c=color_cond[ix],
            s=ss.amount * 5
        )

        ax[0].plot(
            ss.coherence_level.to_numpy(),
            ss.prop,
            c=color_cond[ix],
            label=f"accuracy: {i} CF"
        )
        
        ax[0].plot(
            ss.coherence_level.to_numpy(),
            ss.confidence,
            c=color_cond[ix],
            lw=5,
            alpha=0.2,
            label=f"mean confidence: {i} CF"
        )

    binz = data.coherence_level.unique()
    binz.sort()
    binz = binz - 0.014 # centering the bin value

    color_cond = ["red", "blue"]

    for ix, i in enumerate(["high", "low"]):
        subset = data.loc[
            (data.counterfactual_label == i) &
            (data.response_correct == True)
        ]
        level = mode(subset.coherence_level)[0]
                
        n, bins, patches = ax[1].hist(subset.coherence_level, bins=binz, color=color_cond[ix], ec="black", alpha=0.2, linewidth=0, histtype="stepfilled", label=f"{i}")
        ax[1].axvline(level, color=color_cond[ix], linestyle="dotted")

        (mu, sigma) = norm.fit(subset.coherence_level)
        norm.pdf(bins, level, sigma)
        fake_x = np.linspace(0,bins[-1], num=100)
        gauss = norm.pdf(fake_x, level, sigma)
        ax[1].plot(fake_x, gauss, color_cond[ix])

        bar = data.loc[data.counterfactual_label == i].response_correct.mean()
        ax[0].axhline(bar, linestyle="dashed", c=color_cond[ix])
        ax[0].axvline(level, linestyle="dotted", c=color_cond[ix])
    
    subject = data.subject.unique()[0]
    trials = data.trial_number.unique()[[0,-1]]
    ax[0].set_title(f"SUB-ID: {subject} | trial: {trials[0]}-{trials[1]}")
    plt.tight_layout()

    ax[0].legend(fontsize="x-small")
    ax[1].legend(fontsize="x-small")
    ax[1].set_title(f"Coherence levels with correct responses")

    plt.savefig(output_path)


def print_estimates(data, output_file):
    steps = data.coherence_level.unique()
    cond_labels = data.counterfactual_label.unique()

    f, ax = plt.subplots(1, 2, figsize=(10,5.5))
    plt.tight_layout()

    x = np.linspace(-0.2, 1.2, num=500)
    
    for ix, cond in enumerate(cond_labels):
        cond_data = data.loc[
            data.counterfactual_label == cond
        ]
        coherence, prob_correct = np.split(cond_data.groupby("coherence_level").response_correct.mean().reset_index().to_numpy(), 2, 1)
        coherence = coherence.flatten()
        prob_correct = prob_correct.flatten()

        wh = PsychometricCurve(model='wh', guess_rate_lims=[cf_value, cf_value+0.000001]).fit(coherence, prob_correct)
        curve = wh.predict(x)

        coherence_median = np.median(cond_data.loc[cond_data.response_correct==True].coherence_level.to_numpy())

        coherence_sigmoid_mean = steps[np.argmin(np.abs(steps - wh.coefs_["mean"]))]
        
        coherence_outer = np.percentile(cond_data.loc[cond_data.response_correct==True].coherence_level.to_numpy(), 90)

        coherence_split_distance = coherence_median - (coherence_median - coherence_sigmoid_mean)/2

        coherence_split = steps[np.argmin(np.abs(steps - coherence_split_distance))]

        all_good = coherence_sigmoid_mean < coherence_split < coherence_median < coherence_outer

        if not all_good:
            coherence_split = steps[np.argmax(steps < coherence_sigmoid_mean)]

        accuracy = np.mean(cond_data.response_correct)
        
        print(cond, coherence_sigmoid_mean, coherence_split, coherence_median, coherence_outer, all_good)

        for i in steps:
            ax[ix].axvline(i, lw=0.5, c="gray")

        ax[ix].set_ylim(-0.1, 1.1)
        ax[ix].set_ylabel("proportion of correct responses")
        ax[ix].set_xlim(0,0.7)
        ax[ix].set_xlabel("coherence [proportion of target dots]")
        ax[ix].set_xticks(np.linspace(0.0, 0.6, num=7))
        ax[ix].plot(x, curve, label=f"Curve fit", c=colours[ix])
        ax[ix].scatter(coherence, prob_correct, c=colours[ix], edgecolors="black", alpha=0.5, label=f"Data")

        ax[ix].axhline(accuracy, lw=1, c="purple", label="overall accuracy")
        ax[ix].axhline(0.5, lw=1, c="orange", label="50% accuracy")

        ax[ix].axvline(coherence_median, lw=2, c="green", label="median correct coherence level")
        ax[ix].axvline(coherence_split, lw=2, c="orange", label="coherence at split difference")
        ax[ix].axvline(coherence_outer, lw=2, c="magenta", label="outer bound 90%")
        ax[ix].axvline(coherence_sigmoid_mean, lw=2, c="yellow", label="sigmoid mean")

        ax[ix].legend(loc=4, fontsize="xx-small")

        ax[ix].set_title(all_good)

    plt.savefig(output_path)


class SerialPortTriggers():
    def __init__(self, duration=0.001, port="COM4", fake=False, trigger_range=[0,127]):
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
