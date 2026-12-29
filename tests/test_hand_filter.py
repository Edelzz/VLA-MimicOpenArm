import unittest
import numpy as np
from tools.openarm.hand_filter import OneEuro, crossing_lags


class TestFilter(unittest.TestCase):
    def test_reset(self):
        f = OneEuro()
        f.update([1,0,0],0.)
        self.assertIsNone(f.update(None,.01))
        np.testing.assert_equal(f.update([0,0,0],.02),[0,0,0])
        np.testing.assert_equal(f.update([1,0,0],.5),[1,0,0])
        with self.assertRaises(ValueError):
            f.update([0,0,0],.5)

    def test_jitter_and_response(self):
        f = OneEuro()
        x = np.tile([.001,-.001],60)
        y = [f.update([v,0,0],i/30)[0] for i,v in enumerate(x)]
        self.assertLess(np.std(y),np.std(x))
        self.assertGreater(f.update([.2,0,0],4.)[0],.1)

    def test_lag(self):
        rows=np.zeros((100,8))
        rows[:,0]=np.arange(100)*.01
        rows[:,1]=rows[:,0]-.5
        rows[:,4]=rows[:,1]-.06
        np.testing.assert_allclose(crossing_lags(rows),[60])
        rows[52:,7]=1
        self.assertFalse(crossing_lags(rows))


class TestTrackingTrial(unittest.TestCase):
    def test_matching_cues_and_missing_frames(self):
        from tools.openarm.vision import TrackingTrial
        image = np.zeros((480,640,3),np.uint8)
        trials = [TrackingTrial(name) for name in ("hand","tag")]
        for trial in trials:
            for tick in range(401):
                point = None if tick == 30 else np.array([320,240])
                trial.update(image,point,tick/10,3.)
            self.assertTrue(trial.done)
            self.assertEqual(len(trial.data),6)
            hold = np.array(trial.data[1,"HOLD"])
            self.assertEqual(np.isnan(hold[:,1]).sum(),1)
        for phase in trials[0].data:
            np.testing.assert_equal(trials[0].data[phase],trials[1].data[phase])
