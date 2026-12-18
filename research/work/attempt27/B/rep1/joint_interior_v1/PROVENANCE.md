# Joint interior candidate

Parent consensus_surface_v1 is frozen. Only the final hand setpoint decision changes after tick400 and completed bridge. The original ACT, first-ball source, arm proposal, collision checks, support guard, and physical limits remain. Each hand target has a fixed inset min(0.05 rad, 5% joint range), with original0.08rad hand slew. Final path and support are rechecked. Unknown dynamics and grasp loss remain trial outcomes. This is motivated by A018 free-space near-stop numerical excursions, not a claim that all contact-driven excursions share that cause.
