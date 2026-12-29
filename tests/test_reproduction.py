"""Serial integration checks against the frozen benchmark."""
import csv
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import run


class ReproductionTests(unittest.TestCase):
    def invoke(self, *args, status=0):
        result = subprocess.run(
            [sys.executable, str(ROOT / 'run.py'), *map(str, args)],
            cwd=self.temp, capture_output=True, text=True,
        )
        self.assertEqual(result.returncode, status, result.stdout + result.stderr)
        return result

    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.temp = Path(work.name)

    def test_reference_draw_and_code(self):
        self.assertEqual(run.report.check(), 4948)
        draw = run.holdout.load(ROOT / 'targets' / 'results' / 'draw')
        self.assertEqual(len(set(seed for _, seed in draw)), 6000)
        self.assertEqual(draw, run.holdout.plan(330810861580557009730835625146275966201))

    def test_master_seed_preserves_all_digits(self):
        master = 2**100 + 17
        args = run.arguments(['--seed', str(master), '--holdout'])
        self.assertEqual(args.seed, master)
        folder = self.temp / 'manifest'
        run.holdout.draw(folder, master)
        self.assertEqual(run.holdout.load(folder), run.holdout.plan(master))
        self.assertNotEqual(run.holdout.plan(master)[0], run.holdout.plan(master + 1)[0])

    def test_invalid_inputs_refused(self):
        for args in (['--seed', '-1'], ['--seed', '1.5'], ['--seed', '0', '--holdout', '--task', 'buds'],
                     ['--seed', '1', '--published'], ['--task', 'unknown']):
            self.invoke(*args, status=2)

    def test_trial_matches_archive_and_repeats(self):
        for out in ('first', 'again'):
            self.invoke('--seed', '240000', '--no-video', '--out', out)
        saved = self.temp / 'first' / 'scores.json'
        self.assertEqual(saved.read_bytes(), (self.temp / 'again' / 'scores.json').read_bytes())
        actual = json.loads(saved.read_text())
        self.assertEqual([r['task'] for r in actual], list(run.report.TASKS))
        for row in actual:
            path = ROOT / 'targets' / 'results' / (row['task'] + '.csv')
            with path.open() as f:
                expected = next(csv.DictReader(f))
            for key, value in row.items():
                if key == 'task':
                    continue
                if isinstance(value, str):
                    self.assertEqual(expected[key], value)
                else:
                    self.assertAlmostEqual(float(expected[key]), value, delta=0.000011)
        self.invoke('--seed', '240000', '--no-video', '--out', 'first', status=1)
        self.assertEqual(saved.read_bytes(), (self.temp / 'again' / 'scores.json').read_bytes())

    def test_no_replacement_on_failure_or_invalid_push(self):
        for seed, name, task in ((240551, 'miss', 'buds'), (139884901990091, 'error', 'push')):
            self.invoke('--seed', seed, '--task', task, '--no-video', '--out', name, status=1)
            row, = json.loads((self.temp / name / 'scores.json').read_text())
            self.assertEqual(row['seed'], str(seed))
            self.assertEqual(row['ok'], 0)
            if name == 'error':
                self.assertIn('No safe push', row['error'])
            else:
                self.assertGreater(row['rotation_deg'], 12)


if __name__ == '__main__':
    unittest.main()
