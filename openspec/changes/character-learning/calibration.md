# Calibration of linear policies

The original log of the stand was preserved under the name "Yya", revision of 15314. In the window from 20 000 events was 2 734 hero decision. For 860 combat decisions, the magazine contained simultaneously permissible actions, HP hero and goals, executed action and the result of the round. The remaining 1 874 solutions lack data to reproduce the inputs of policy.

Linear ridge regression restored 164 from the 164 to the control sample for traits known at the time of decision. The training sample contained 696 actions. The split is chronological and saves rounds of one fight in one sample. Training the second model on a continuous round gave RMSE 0,05903 vs. 0,05964 at the average for the training sample. The historical outcome takes into account the damage received and inflicted, round time and escape.

In each of the seven different menus, the hero always chose the same action. In the calibrated sample, there are outcomes of attack and powerful impact. Coefficients describe a historical sample. To include corrections prior, you need outcomes of comparable actions from a versioned recorder.

The report on local exports of the journal is reproduced by the following team.

```sh
python -m hero_remote.learning_calibration .bench/learning-yya.json
```

Results, versions and coefficients are stored in [calibration.json](calibration.json).

For the new registrar, the team accepts JSON of the saved world. `--actor` and `--situation` parameters limit the report to a specific character and situation. JSON includes prior version, feature version, odds and variant coverage. For example, `python -m hero_remote.learning_calibration saved-world.json --actor hero --situation combat > combat-calibration.json` generates a hero fight report for prior update validation.

## Cold Start and Everyday Solutions

In seed enclosures 1, 7 and 42 gathered 935 completed responses to the invitation to talk. Everyone was consenting, so you can't judge the effect of failure on this corpus. In the control samples of the hero, the current prior reproduced from 97,6% before 98,7% decisions. Linear regression in these samples reproduced from 96,5% before 97,4%.

To respond to the invitation, we add observable mood and fatigue signals. When compared to historical episodes, the presence of these fields distinguishes the new assessment from the previous one. Vector version and loaded weights are compatible. In residents with shift schedules, a free evening depends on sociability, company needs, confidence and fatigue.

The `python tools/character_learning_bench.py --seeds 1 7 42 --seconds 1300 --verify-replay` test replicated the same solutions before the training started. After training with a local teacher, the number of completed errands remained equal to 35 for the heroes and 54 for the adventurers in both branches, there were no defeats. This run did not appeal to Jev.
