import subprocess, sys, unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
class TestWorldPreviewSpawnIntegration(unittest.TestCase):
    def test_preview_shows_spawn_for_both_profiles(self):
        for profile in ("baseline_001","resource_density_half_001"):
            with self.subTest(profile=profile):
                result=subprocess.run([sys.executable,"run_world_preview.py","--seed","17","--profile",profile],cwd=ROOT,text=True,capture_output=True,check=True)
                self.assertIn(f"profile={profile}",result.stdout)
                self.assertIn("Spawn: (",result.stdout)
                self.assertIn("A = spawn",result.stdout)
                self.assertIn("Terrain + water layer",result.stdout)
                self.assertIn("Resource layer",result.stdout)
if __name__=="__main__": unittest.main()
