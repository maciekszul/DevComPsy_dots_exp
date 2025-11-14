import numpy as np
import matplotlib.pyplot as plt


class N_up_M_down():
    """
    N up M down staircase class with tracking of multiple staircases
    """
    def __init__(self, N, M, n_steps=20, names_staircases=["high", "low"]):
        self.settings = dict()
        self.settings["N"] = N
        self.settings["M"] = M
        self.settings["n_staircases"] = len(names_staircases)
        self.settings["n_steps"] = n_steps
        self.settings["names_staircases"] = names_staircases
        
        self.order_name = {
            i: self.settings["names_staircases"][i] for i in range(self.settings["n_staircases"])
        }
        self.name_order = {
            self.settings["names_staircases"][i]: i for i in range(self.settings["n_staircases"])
        }

        self.step_tracker = {
            i: 0 for i in self.settings["names_staircases"]
        }

        self.correct_tracker = {
            i: 0 for i in self.settings["names_staircases"]
        }

        self.incorrect_tracker = {
            i: 0 for i in self.settings["names_staircases"]
        }

        self.step_history = {
            i: [] for i in self.settings["names_staircases"]
        }

        self.response_history = {
            i: [] for i in self.settings["names_staircases"]
        }
    

    def check_steps(self, step):
        if step < 0:
            return 0
        elif step >= self.settings["n_steps"] - 1:
            return self.settings["n_steps"] - 1
        else:
            return step
    

    def response(self, correct, staircase, return_step=True):
        if isinstance(bool(correct), bool):
            correct = bool(correct)
        else:
            raise ValueError("Provided 'correct' value is not boolean and cannot be converted into boolean")
        
        if self.correct_tracker[staircase] >= self.settings["N"]:
            self.correct_tracker[staircase] = 0
            self.step_tracker[staircase] += 1

        elif self.incorrect_tracker[staircase] >= self.settings["M"]:
            self.incorrect_tracker[staircase] = 0
            self.step_tracker[staircase] -= 1

        if correct:
            self.correct_tracker[staircase] += 1
            self.incorrect_tracker[staircase] = 0
            
        elif not correct:
            self.correct_tracker[staircase] = 0
            self.incorrect_tracker[staircase] += 1
        
        self.step_tracker[staircase] = self.check_steps(self.step_tracker[staircase])
        
        self.step_history[staircase].append(self.step_tracker[staircase])
        self.response_history[staircase].append(correct)
        
        if return_step:
            return self.step_tracker[staircase]
    

    def reset_history(self):
        self.step_history = {
            i: [] for i in self.settings["names_staircases"]
        }

        self.response_history = {
            i: [] for i in self.settings["names_staircases"]
        }
    

    def set_steps(self, step, staircase):
        if staircase in self.settings["names_staircases"]:
            self.step_tracker[staircase] = step
        else:
            raise ValueError("Undefined staircase name")


    def print_staircase_history(self, staircase, prefix=""):
        results = np.array(self.step_history[staircase])
        correct_response = np.array(self.response_history[staircase])
        n_responses = len(self.response_history[staircase])
        width = int(round(n_responses / 10))
        height = (self.settings["n_steps"] / 2) * 0.5
        response_ix = np.arange(n_responses)

        f, ax = plt.subplots(1, 1, figsize=(width, height), facecolor="white")
        ax.plot(response_ix, results, lw=1, c="black")
        ax.scatter(response_ix[correct_response == 0], results[correct_response == 0], c="red", zorder=999, label="Incorrect")
        ax.scatter(response_ix[correct_response == 1], results[correct_response == 1], c="green", zorder=998, label="Correct")
        ax.set_ylim(-1, self.settings["n_steps"]+1)
        ax.legend(title=staircase)
        ax.set_yticks(np.arange(self.settings["n_steps"]).astype(int))
        ax.set_ylabel("Staircase Steps")
        ax.set_xlabel("Trials")
        plt.tight_layout()
        plt.savefig(f"{prefix}staircase-{staircase}.png")


