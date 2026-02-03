def test_lib_imports():
    import importlib
    atu = importlib.import_module('lib.adaptive_tuning_util')
    dmu = importlib.import_module('lib.diamond_music_utils')
    assert hasattr(atu, 'set_accidentals')
    assert hasattr(dmu, 'build_all_ratios')
