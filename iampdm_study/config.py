"""Study settings. Everything specific to the WIVW study is defined here."""

PARTICIPANTS = tuple(range(1, 26))

# Name in the paper -> label in the column Switchbox.active
CONTROLLERS = {"NIA": "human_based", "RBDM": "rule_based", "IAMPDM": "Non_linear_mpc"}

N_SCENARIOS = 4
N_BLOCKS = N_SCENARIOS * len(CONTROLLERS)        # 12 controller blocks per participant

# Scenario file (3 or 4) that contains Delayed Remaining, per participant (WIVW protocol).
# The other one contains Delayed Crossing. Scenarios 1 and 2 are not analysed.
REMAINING_SCENARIO = dict(zip(PARTICIPANTS, [
    4, 4, 3, 3, 4, 3, 4, 4, 3, 4,       # participants  1-10
    3, 4, 4, 4, 3, 3, 4, 3, 4, 4,       # participants 11-20
    3, 4, 3, 4, 4,                      # participants 21-25
]))
INSTRUCTIONS = {"crossing": "Delayed Crossing", "not_crossing": "Delayed Remaining"}

# Blocks dropped before the scenarios are numbered (block numbers as printed by `split`).
# Dropping the first attempt or the repeat gives the same scenario labels; the choice
# only decides which recording of the block is used.
DROP_BLOCKS = {
    #3: ((3,), "NIA block recorded twice (blocks 3 and 4); the repeat is used"),
    #9: ((4, 5), "blocks 4-5 repeated as blocks 6-7 after a restart; the repeat is used"),
}

# Participants excluded from the objective analysis
EXCLUDED = {21: "technical problems during the experiment"}

# Columns of the recordings
TIME, VEH_Y, VEH_V, PED_Y = "Messzeitpunkt", "Vehicle.Y", "Vehicle.v", "nlme.ped_y"
REPETITION, CONTROLLER = "Switchbox.repetitions", "Switchbox.active"
USED_COLUMNS = [TIME, VEH_Y, VEH_V, PED_Y, REPETITION, CONTROLLER]   # all others are not used

# Splitting the raw recordings (step `split`)
DRIVE_END_DROP_M = (20.0, 30.0)     # Vehicle.Y drops by 20-30 m: drive finished
RESET_JUMP_M = 60.0                 # Vehicle.Y drops by more than 60 m: next drive starts
CROSSED_M = 2.0                     # pedestrian walked more than this before the vehicle passed: crossed first

# Drives in the split files (step `analyse`)
DRIVE_RESET_M = 50.0                # backward jump of the vehicle = start of a new drive
MAX_TIME_GAP_MS = 1000              # larger gap between two samples = start of a new drive
MIN_DRIVE_SAMPLES = 200             # shorter drives are aborted starts

# Metrics (definitions as in the first version of the paper)
FIRST_SAMPLE = 99                   # samples before this index are skipped
PED_SPEED_WINDOW = 500              # moving average of the pedestrian speed [samples]
CONFLICT_DIST_M = 1.0               # evaluation stops when pedestrian and vehicle are this close

# metric key: (y-axis label of the box plot, column header of the LaTeX table)
METRICS = {
    "crossing_time": ("Crossing time in s",      r"$T_{\ml{end}}$ in s"),
    "avg_TTC":       ("Average TTC in s",        r"$TTC_{\ml{avg}}$ in s"),
    "avg_DST":       (r"Average DST in m/s$^2$", r"$DST_{\ml{avg}}$ in $\frac{m}{s^2}$"),
}

# Pedestrian road check (step `road-check`)
TURN_BACK_M = 0.5                   # pedestrian went into the road and came back by more than this
START_OFFSET_M = 0.5                # drive starts with the pedestrian away from the start position
