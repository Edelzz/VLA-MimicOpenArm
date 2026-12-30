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

    def test_synthetic_rgbd(self):
        import pyrealsense2 as rs
        from tools.openarm.webcam_input import RGBDInput
        intr = rs.intrinsics()
        intr.width, intr.height = 640, 480
        intr.fx, intr.fy, intr.ppx, intr.ppy = 500., 500., 320., 240.
        with tempfile.TemporaryDirectory() as folder:
            cfg = Path(folder)/"pinch.json"
            cfg.write_text('{"close":0.51,"reopen":0.75}')
            source = RGBDInput(cfg, intr, synthetic=True)
        points = np.tile([360.,220.],(21,1))
        points[5,0] -= 50
        points[17,0] += 50
        points[8,0] += 80
        depth = np.full((480,640), np.nan)
        depth[218:223,358:363] = .5
        depth[220,360] = 4.
        first = source.command(points,1.,depth)
        self.assertEqual(first.tracker,"synthetic")
        np.testing.assert_allclose(first.xyz_camera_m,[.04,-.02,.5],atol=1e-6)
        self.assertEqual(first.grip,1.)
        for i,(gap,grip) in enumerate([(60,1.),(51,0.),(60,0.),(75,1.)]):
            points[8,0] = 360+gap
            self.assertEqual(source.command(points,1.1+i*.1,depth).grip,grip)
        raised = source.command(points-[0,80],2.,np.roll(depth,-80,axis=0))
        self.assertAlmostEqual(raised.xyz_camera_m[1]-first.xyz_camera_m[1],-.08)
        depth[:] = 0
        depth[218:221,358:362] = .5
        for hand, frame in [(None,depth),(points,None),(points,depth),(points,depth.T)]:
            cmd = source.command(hand,3.,frame)
            self.assertFalse(cmd.valid)
            self.assertIsNone(cmd.xyz_camera_m)
            self.assertIsNone(cmd.grip)

    def test_rgbd_to_sim(self):
        from unittest.mock import patch
        import pyrealsense2 as rs
        from tools.openarm import view_pedestal as sim
        from tools.openarm.webcam_input import RGBDInput
        intr = rs.intrinsics()
        intr.width, intr.height = 640, 480
        intr.fx, intr.fy, intr.ppx, intr.ppy = 500., 500., 320., 240.
        with tempfile.TemporaryDirectory() as folder:
            cfg = Path(folder)/"pinch.json"
            cfg.write_text('{"close":0.51,"reopen":0.75}')
            source = RGBDInput(cfg, intr, synthetic=True)
        model, data = sim.load_home(tabletop=True)
        ref, home, _, left = sim.prepare_mimic(model, data)
        stream = planar_stream(ref)
        p = np.tile([320.,240.],(21,1))
        p[5,0] -= 50
        p[17,0] += 50
        def step(t, up, gap, depth, expected):
            p[8,0] = 320 + gap
            cmd = source.command(p-[0,up], t, np.full((480,640),depth))
            previous = data.ctrl.copy()
            with patch.object(sim.time, "monotonic", return_value=t+.01):
                state, applied = sim.apply_webcam(model,data,stream,cmd,t+.001)
            self.assertEqual(state, expected)
            if applied is None:
                np.testing.assert_array_equal(data.ctrl, previous)
            sim.mujoco.mj_step(model,data,nstep=100)
            sim.mujoco.mj_forward(model,data)
            np.testing.assert_array_equal(data.ctrl[left],home[left])
        step(1.,0,90,.5,"ANCHOR")
        for i in range(1,15):
            step(1+i*.1,40,90 if i<=7 else 0,.5,"TRACK")
            if i == 7:
                self.assertGreater(sim.finger_gap_mm(model,data),130)
        self.assertLess(sim.finger_gap_mm(model,data),1)
        self.assertAlmostEqual(stream.target.xyz_robot_m[2]-ref[2],.02,delta=.001)
        self.assertAlmostEqual(sim.jaw_center(data)[2],ref[2]+.02,delta=.002)
        print("RGBD synthetic Z ref/target/FK mm", np.round(np.array(
            [ref[2],stream.target.xyz_robot_m[2],sim.jaw_center(data)[2]])*1000,2))
        step(2.5,0,90,0,"HOLD")
        step(2.6,0,90,.5,"ANCHOR")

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
