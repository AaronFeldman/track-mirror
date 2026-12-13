import tempfile
import unittest
from pathlib import Path
import tomllib
from configure_spotify_gpu import updated, configure

class TestGPU(unittest.TestCase):
    def test_user_example(self):
        s='[spotify]\n#extra_arguments = []\n#extra_arguments = ["--disable-gpu"]\n'
        self.assertEqual(tomllib.loads(updated(s))['spotify']['extra_arguments'], ['--disable-gpu'])
        self.assertTrue(updated(s).endswith(s.split('\n',1)[1]))
    def test_existing_args(self):
        s='[spotify]\nextra_arguments = ["--audio-api=pulseaudio", "--ozone-platform=wayland"] # keep\n[other]\nname="x"\n'
        r=updated(s)
        self.assertIn('# keep',r)
        self.assertEqual(tomllib.loads(r)['spotify']['extra_arguments'],['--disable-gpu','--audio-api=pulseaudio','--ozone-platform=wayland'])
        self.assertEqual(tomllib.loads(r)['other'],{'name':'x'})
    def test_multiline(self):
        s='[spotify]\nextra_arguments = [\n # comment\n "--foo",\n]\n'
        self.assertEqual(tomllib.loads(updated(s))['spotify']['extra_arguments'],['--disable-gpu','--foo'])
    def test_empty_array(self):
        self.assertEqual(tomllib.loads(updated('[spotify]\nextra_arguments = [ # hi\n]\n'))['spotify']['extra_arguments'],['--disable-gpu'])
    def test_no_table(self):
        self.assertEqual(tomllib.loads(updated('[other]\nx=1\n'))['other'],{'x':1})
    def test_idempotent(self):
        s='[spotify]\nextra_arguments=["--disable-gpu"]\n'
        self.assertEqual(updated(s),s)
    def test_bad_config(self):
        for s in ('[spotify]\nextra_arguments=1', '[spotify]\nextra_arguments=["--enable-gpu"]', 'spotify.extra_arguments=["--foo"]', '[spotify\n'):
            with self.assertRaises(ValueError): updated(s)
    def test_system_copy(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t); c=p/'user'/'spotify-launcher.conf'; system=p/'system'; state=p/'state'
            orig='[spotify]\nextra_arguments=["--foo"]\n'; system.write_text(orig)
            b=configure(c,system,state)
            self.assertEqual(system.read_text(),orig)
            self.assertTrue((b/'user-config-was-absent').exists())
            self.assertEqual(tomllib.loads(c.read_text())['spotify']['extra_arguments'],['--disable-gpu','--foo'])
            self.assertIsNone(configure(c,system,state))
    def test_user_backup(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t); c=p/'user'; c.write_text('[spotify]\n'); orig=c.read_bytes()
            b=configure(c,p/'system',p/'state')
            self.assertEqual((b/'spotify-launcher.conf.before').read_bytes(),orig)
            self.assertIsNone(configure(c,p/'system',p/'state'))
    def test_symlink(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t); real=p/'real'; real.write_text('[spotify]\n'); c=p/'user'; c.symlink_to(real)
            with self.assertRaises(ValueError): configure(c,p/'system',p/'state')
            self.assertEqual(real.read_text(),'[spotify]\n')
    def test_no_config(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t); c=p/'user'; configure(c,p/'system',p/'state')
            self.assertEqual(tomllib.loads(c.read_text())['spotify']['extra_arguments'],['--disable-gpu'])

if __name__=='__main__': unittest.main()
