"""One policy call and one final-command record through the public session."""
from b2d.lab.service import LabSession, main


class GolfSession(LabSession):
    def action_metadata(self):
        return dict(controller=dict(self.policy.control_report),
                    controller_module=type(self.policy).__module__)


if __name__=='__main__':
    main(session_type=GolfSession)
