import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
import httpx

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'models'))
from export.motion_profile import BONES
from backend.app.main import app


class MotionMapTests(unittest.TestCase):
    def test_performer_handedness_and_complete_finger_mapping(self):
        self.assertEqual(BONES['rightHand'],'L_Hand')
        self.assertEqual(BONES['leftHand'],'R_Hand')
        self.assertEqual(BONES['leftLittleDistal'],'R_Pinky_3')
        self.assertEqual(BONES['rightThumbMetacarpal'],'L_Thumb_1')
        self.assertEqual(len(BONES),44)
        self.assertEqual(len([name for name in BONES if any(f in name for f in ['Thumb','Index','Middle','Ring','Little'])]),30)


class MotionDeliveryTests(unittest.IsolatedAsyncioTestCase):
    async def test_profile_delivery_and_missing_legacy_artifact(self):
        with tempfile.TemporaryDirectory() as directory, patch.dict(os.environ,{'STORAGE_DIR':directory}):
            payload={'schema':'signify-motion-v1','coordinates':'Y-up/front+Z/metres'}
            Path(directory,'sample.motion.json').write_text(json.dumps(payload))
            async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),base_url='http://test') as client:
                response=await client.get('/api/preview-motion/sample')
                self.assertEqual(response.status_code,200)
                self.assertEqual(response.json(),payload)
                self.assertEqual(response.headers['cache-control'],'no-store')
                missing=await client.get('/api/preview-motion/old-job')
                self.assertEqual(missing.status_code,404)
                self.assertIn('fresh preview',missing.json()['detail'])

    async def test_invalid_stem_is_rejected(self):
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),base_url='http://test') as client:
            self.assertEqual((await client.get('/api/preview-motion/bad.id')).status_code,400)
