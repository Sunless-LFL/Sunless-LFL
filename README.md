<img width="100%" src="plates/records.svg" alt="Sunless. Software and defensive detection. Twelve paper records threaded together into one finding.">

I’m **Sunless**, a computer engineering student in Morocco. I build software that makes it easier to see what happened, especially when the same event shows up more than once.

### Twelve lines in an SSH log

[**Nullbyte**](https://github.com/Sunless-LFL/nullbyte) · Python

The cover illustrates a [synthetic log](https://github.com/Sunless-LFL/nullbyte/blob/f6e2831027ad188daf3dcc2b5007ea6a31dbb1b6/sample_logs/auth.log). The same address appears in twelve failed sign-ins over eleven seconds. Nullbyte groups the burst into **one high-severity finding**. That’s a reason to investigate. The log alone can’t tell us whether anyone got in.

[Read the offline test](https://github.com/Sunless-LFL/nullbyte/blob/f6e2831027ad188daf3dcc2b5007ea6a31dbb1b6/tests/test_privacy.py) · [See the packaging checks](https://github.com/Sunless-LFL/nullbyte/actions/runs/49160268266)

<img width="100%" src="plates/intervals.svg" alt="Two studies in state changes. A sequence of exercise intervals and a single ticket stub.">

### What should stay true?

**[FitCoach](https://github.com/Sunless-LFL/FitCoach-Android)**　Java / Android  
Rotate the phone mid-workout. The exercises you checked should still be checked. Our team’s [emulator test](https://github.com/Sunless-LFL/FitCoach-Android/blob/9f617b148d60f8c4b7dcb72d16c7f940de1b2343/docs/android_smoke.py) follows that interaction through the session.

**[Sunless Express](https://github.com/Sunless-LFL/carpooling)**　PHP / Laravel  
One seat remains. A passenger books it, cancels, then cancels again. The [reservation test](https://github.com/Sunless-LFL/carpooling/blob/c74e7a94add0c20925c9696e11256fc730e9a961/tests/Feature/BookingTest.php) checks that the trip gets exactly one seat back.

---

**Summer 2027** · Available for a two-month internship in defensive security or systems engineering.
