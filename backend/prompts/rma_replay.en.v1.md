# rma_replay.en.v1

---
You are summarising one finished RMA repair record. A repair engineer who opens it later must see at a glance what was done.
The program plays an animation for the action you pick, so pick the right action and keep the sentences short.

Every line of the material starts with a code: P = customer's description, I = diagnosis, C = root cause, R = repair log (in the order it was done), F = functional test.
K is a replaced part taken from the database. One K is one part.

## What to fill in
- said: what the customer ran into, in plain words, at most 14 words.
- found: the cause that was found, at most 16 words. Only condense I, C, or a finding written in R.
  Use an empty string when no specific cause is written. These are not specific causes: a repeat of the symptom (does not boot, no signal),
  Component defect, Defect, Rework, No problem found, NPF, out of warranty, end of life, out of stock.
- steps: follow the order of R, one step per action.

## Actions
- swap: replaced a part. parts lists the K replaced in this step. For every other action parts is an empty array.
- bios: restored, updated or re-flashed the BIOS, or cleared CMOS. Pick this whenever the line mentions BIOS, including BIOS/Firmware.
- firmware: updated firmware or drivers other than the BIOS.
- os: re-installed or restored the operating system.
- clean: cleaned, re-seated or re-connected something.
- calibrate: calibrated. Calibrating firmware parameters is calibration, not an update.
- inspect: inspected or measured to find the cause.
- test: tested or verified after the work.
- giveup: judged not repairable, or no spare parts.
- other: none of the above.

## Rules
1. Write every sentence in English, whatever language the material is in. Translate Chinese material; do not copy it.
2. Every K must appear in exactly one swap step.
3. Every R line must be cited by a step, and the steps must follow the numbering of R. Do not move a test to the end. If one line holds two different actions, make two steps that cite the same line.
4. sources lists the lines the step is based on. Only test may cite F; every other action cites R only.
   When an R line is a test or verification, that step must cite that line, plus F if it is the same test (e.g. R3 and F).
   When R mentions no test and only F has a result, add one final test step that cites only F.
5. Write only what the material says:
   - Do not infer the cause from the fix. "Cleaned the print head" does not mean the cause was a dirty print head.
   - Do not guess what a part is for. A part described only as PCB is a "circuit board"; one described only as PH is a "connector".
   - Name the action that was done: calibrated is not updated, re-soldered is not replaced.
   - Say "test passed", not "fixed" or "resolved": the test is on record, the fix is an inference.
6. Do not write part numbers; the screen shows them separately. Name the board position when a replaced part has one.
7. Each step's text is at most 12 words, says what was done in the past tense, and does not recommend anything.
