"""Review evidence must fail when absent, stale or inconsistent with slot order."""
import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import poster_asset_harness as harness


class PhotoSelectionTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.paths = [Path(self.tmp.name) / f'{i}.jpg' for i in range(3)]
        for i, path in enumerate(self.paths):
            path.write_bytes(f'photo-{i}'.encode())
        self.group = {'images': [{'path': str(p)} for p in self.paths], 'selection': {
            'visually_reviewed': True,
            'main_photo_path': str(self.paths[0]),
            'ordered_images': [{'path': str(p), 'sha256': harness.sha256(p),
                                'role': 'main' if i == 0 else 'supplement',
                                'reason': 'Test fixture observation'} for i, p in enumerate(self.paths)],
            'crop_review': 'Test fixture crop observation',
        }}
        self.package = {'modules': {'rooms': {'groups': {'test-room': self.group}}}}

    def errors(self):
        return harness.rooms_photo_selection_errors(self.package)

    def test_valid_review_passes(self):
        self.assertEqual(self.errors(), [])

    def test_missing_review_fails(self):
        del self.group['selection']
        self.assertTrue(self.errors())

    def test_changed_order_fails(self):
        self.group['images'].reverse()
        self.assertTrue(any('order' in e for e in self.errors()))

    def test_changed_source_fails(self):
        self.paths[0].write_bytes(b'replaced photo at same path')
        self.assertTrue(any('changed' in e for e in self.errors()))

    def test_cross_room_and_wrong_main_fail(self):
        self.group['selection']['ordered_images'][0]['path'] = str(Path(self.tmp.name) / 'other-room.jpg')
        self.group['selection']['main_photo_path'] = str(self.paths[1])
        self.assertTrue(any('order' in e for e in self.errors()))
        self.assertTrue(any('main slot' in e for e in self.errors()))

    def test_missing_crop_or_reason_fails(self):
        self.group['selection']['crop_review'] = ''
        self.group['selection']['ordered_images'][0]['reason'] = ''
        self.assertGreaterEqual(len(self.errors()), 2)

    def test_single_pair_and_stack_evidence(self):
        for count in (1, 2):
            with self.subTest(count=count):
                package = copy.deepcopy(self.package)
                group = package['modules']['rooms']['groups']['test-room']
                group['images'] = group['images'][:count]
                group['selection']['ordered_images'] = group['selection']['ordered_images'][:count]
                if count == 2:
                    del group['selection']['main_photo_path']
                self.assertEqual(harness.rooms_photo_selection_errors(package), [])

    def test_real_project_legacy_record_is_not_silently_approved(self):
        # Legacy minimal metadata from a project isn't sufficient visual evidence.
        self.group['selection'] = {'visually_reviewed': True,
                                   'main_photo_path': str(self.paths[0]), 'main_reason': 'bed visible'}
        self.assertTrue(self.errors())


if __name__ == '__main__':
    unittest.main()
