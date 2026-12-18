# residual_brake_v5

S006 selects a measured-encoder timing correction to the frozen v31 parent. ACT still produces one actual proposal per original call. The new module does not independently solve grasping and does not claim complete ACT replacement.

After first400 and completed bridge, unexpected hand tracking residual (>0.03rad, one-tick growth>0.01rad, issued hand step<0.02rad, previously issued palm>1mm below measured) latches a right-palm vertical reference10mm above the current pose. It preserves parent finger and left targets,0.04rad right-arm slew,0.08rad tracking and original nominal path checks. A checked cancellation of pending right-arm tracking is attempted if the raised target is unavailable. Once measured and proposed palm rise beyond the floor, ordinary parent control resumes; the first warning is used only once.

Source evidence: old whole-hand-envelope gate triggers after the first excursion in R089/R090 and never triggers in R096/R101. The new legal-history warning leads the0.005rad diagnostic event by6/1/14/3ticks; R096 is a counterexample to the proposed10tick warning horizon. No native contacts, object poses, reward or future observations enter the controller. Official physics and scores unchanged. First400 wrapper returns parent exactly.
