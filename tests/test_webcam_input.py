import tempfile
import unittest
from pathlib import Path

import numpy as np

from tools.openarm.webcam_input import WebcamInput, planar_stream


class WebcamTest(unittest.TestCase):
    def test_plane_and_hold(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/"test.npz"
            np.savez(path,K=[[500,0,320],[0,500,240],[0,0,1]],dist=np.zeros(5),image_size=[640,480])
            config = path.with_suffix(".json")
            config.write_text('{"close":0.5,"reopen":0.75}')
            source = WebcamInput(path,config)
        stream = planar_stream([.32,-.16,.40])
        p = np.tile([320.,240.],(21,1))
        p[5,0] -= 50
        p[17,0] += 50
        p[8,0] += 100
        def send(t, points):
            return stream.update(source.command(points,t,(640,480)),t+.001)
        initial = send(1.,p)
        self.assertEqual(initial.grip,.65)
        moved = send(1.03,p+[40,-40])
        self.assertEqual(moved.grip,1.)
        self.assertEqual(moved.xyz_robot_m[0],.32)
        self.assertLess(moved.xyz_robot_m[1],-.16)
        self.assertGreater(moved.xyz_robot_m[2],.4)
        self.assertIs(send(1.06,None),moved)
        p[8] = p[4]
        self.assertIs(send(1.09,p),moved)
        self.assertEqual(send(1.12,p).grip,0.)
        with self.assertRaises(ValueError):
            source.command(p,1.2,(800,600))

    def test_actuator_hold(self):
        import time
        from unittest.mock import patch
        from tools.openarm import view_pedestal as sim
        model, data = sim.load_home(tabletop=True)
        ref, home, finger, left = sim.prepare_mimic(model,data)
        stream = planar_stream(ref)

        def send(x=0., grip=1., valid=True, age=0.):
            now = time.monotonic()
            cmd = sim.HandCommand(now-age, (x,0.,.5) if valid else None,
                                  grip if valid else None, valid, float(valid),"mediapipe_plane")
            return sim.apply_webcam(model,data,stream,cmd,now)[0]

        self.assertEqual(send(age=.3),"HOLD")
        self.assertEqual(send(),"ANCHOR")
        self.assertEqual(send(.04),"TRACK")
        self.assertAlmostEqual(data.ctrl[finger],sim.grip_target(model,1.))
        keep, target = data.ctrl.copy(), stream.target
        with patch.object(sim,"solve_xyz",return_value=(None,100,.1)):
            self.assertEqual(send(.08,0.),"IK_FAIL")
        self.assertEqual(send(valid=False),"HOLD")
        self.assertEqual(send(.1,0.),"ANCHOR")
        self.assertIs(stream.target,target)
        np.testing.assert_array_equal(data.ctrl,keep)
        self.assertEqual(send(.1,0.),"TRACK")
        np.testing.assert_array_equal(data.ctrl[left],home[left])
        self.assertAlmostEqual(data.ctrl[finger],0.)
