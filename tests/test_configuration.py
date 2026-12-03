import argparse
import json
from pathlib import Path
import tempfile
import unittest
from pedagogy_tool.cli import resolve_generate_options

class ConfigurationTests(unittest.TestCase):
    def options(self, config=None, **values):
        return argparse.Namespace(config=config, rollouts=values.get('rollouts'), depth=values.get('depth'),
                                  seed=values.get('seed'), scene=values.get('scene'))
    def test_defaults_and_command_line_override(self):
        with tempfile.TemporaryDirectory() as directory:
            p=Path(directory)/'config.json';p.write_text(json.dumps({'rollouts':12,'depth':8,'seed':7}))
            args=resolve_generate_options(self.options(str(p),depth=4))
            self.assertEqual((args.rollouts,args.depth,args.seed,args.scene),(12,4,7,'error_correction'))
        args=resolve_generate_options(self.options())
        self.assertEqual((args.rollouts,args.depth,args.seed),(20,10,42))
    def test_invalid_options_do_not_reach_api_setup(self):
        with tempfile.TemporaryDirectory() as directory:
            p=Path(directory)/'bad.json'
            for config in [{'api_key':'not-a-setting'},{'rollouts':True},{'scene':'invalid'},['not','an','object']]:
                p.write_text(json.dumps(config))
                with self.assertRaises(ValueError):resolve_generate_options(self.options(str(p)))
