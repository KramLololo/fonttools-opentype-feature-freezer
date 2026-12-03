import opentype_feature_freezer.cli


def test_parse_feature_tags_and_variant():
    tags, variants = opentype_feature_freezer.cli.parseFeatureSelections(
        "smcp,c2sc,cv01=2"
    )
    assert tags == ["smcp", "c2sc", "cv01"]
    assert variants == {"cv01": 2}


def test_parse_rejects_invalid_variant():
    try:
        opentype_feature_freezer.cli.parseFeatureSelections("cv01=0")
    except ValueError:
        pass
    else:
        raise AssertionError("cv01=0 should be rejected")
