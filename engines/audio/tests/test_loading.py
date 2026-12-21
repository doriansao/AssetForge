"""Run with the audio interpreter. No model downloads or CUDA required."""

import sys
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import generate_audio as audio


class Loading(unittest.TestCase):
    def test_switch_releases_previous_model_before_loading(self):
        def allocate(repo):
            self.assertFalse(audio._LOADED)
            return object()

        models = Mock()
        models.MusicGen.get_pretrained.side_effect = allocate
        models.AudioGen.get_pretrained.side_effect = allocate
        with (
            patch.dict(sys.modules, {"audiocraft.models": models}),
            patch.dict(audio._LOADED, clear=True),
            patch.object(audio.torch.cuda, "is_available", return_value=True),
            patch.object(audio.torch.cuda, "empty_cache") as clear,
        ):
            theme = audio.load("musicgen-medium")
            self.assertIs(audio.load("musicgen-medium"), theme)
            clear.assert_not_called()
            audio.load("audiogen-medium")
            clear.assert_called_once()
            self.assertEqual(list(audio._LOADED), ["audiogen-medium"])
            models.MusicGen.get_pretrained.assert_called_once()
            models.AudioGen.get_pretrained.assert_called_once()
