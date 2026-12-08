import importlib.util
import unittest
from pathlib import Path


def load_tests(loader, tests, pattern):
    """Expose existing function assertions to the registered unittest entry."""
    tests.addTests(unittest.FunctionTestCase(fn, description=name)
                   for name, fn in sorted(globals().items())
                   if name.startswith('test_') and callable(fn))
    return tests


VALIDATOR = Path(__file__).parents[1] / "scripts" / "validate_package_html.py"
SPEC = importlib.util.spec_from_file_location("package_validator", VALIDATOR)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC.loader
SPEC.loader.exec_module(MODULE)


def shell(body: str, css: str) -> str:
    return f'<style>{css}</style><section data-package-style="oriental">{body}</section>'


def test_oriental_style_contract_passes():
    css = ':root{--oriental-content-font:"Sky Heart Clear Serif SC","Songti SC",serif}.pkg{font-family:var(--oriental-content-font)}'
    body = f'<svg><path d="{MODULE.ORIENTAL_HEADER_PATH}"/></svg><div class="benefit__tag">食<img src="food.svg"></div>'
    assert MODULE.validate_oriental_style(shell(body, css), css) == []


def test_oriental_style_contract_rejects_missing_parts():
    css = '.pkg{font-family:serif}'
    body = '<div class="benefit__tag">食</div>'
    violations = MODULE.validate_oriental_style(shell(body, css), css)
    assert len(violations) == 4


def test_oriental_layout_l_without_header_does_not_invent_curved_header():
    css = ':root{--oriental-content-font:"Sky Heart Clear Serif SC"}.oriental-package{font-family:var(--oriental-content-font)}'
    body = '<section class="single-price-roomlist"><div class="single-price-roomlist__price">588</div><div class="single-price-roomlist__rooms">示例房型</div></section>'
    assert MODULE.validate_oriental_style(shell(body, css), css) == []


def test_registered_oriental_l_family_is_rectangular_and_valid():
    skill_root = Path(__file__).parents[1]
    asset = skill_root / "assets/oriental/package-L-oriental.html"
    html = asset.read_text(encoding="utf-8")
    assert 'data-package-family="L-oriental"' in html
    assert 'border-radius:0' in html
    assert MODULE.validate(asset) == []


def test_oriental_style_contract_rejects_sky_heart_benefit_body():
    css = ':root{--oriental-content-font:"Sky Heart Clear Serif SC"}.pkg{font-family:var(--oriental-content-font)}.oriental-benefit__content{font-family:"Sky Heart Clear Serif SC"}'
    body = f'<svg><path d="{MODULE.ORIENTAL_HEADER_PATH}"/></svg><div class="oriental-benefit__content">双人早餐</div>'
    violations = MODULE.validate_oriental_style(shell(body, css), css)
    assert any("权益正文必须保持 PingFang" in item for item in violations)


def test_oriental_header_copy_requires_pingfang_token():
    css = ':root{--oriental-content-font:"Sky Heart Clear Serif SC";--oriental-header-font:"PingFang SC",sans-serif}.pkg{font-family:var(--oriental-content-font)}.oriental-header-copy{font:500 26px/1 var(--oriental-header-font)}'
    body = f'<svg><path d="{MODULE.ORIENTAL_HEADER_PATH}"/></svg><h3 class="oriental-header-copy">\u95e8店&amp;房型</h3>'
    assert MODULE.validate_oriental_style(shell(body, css), css) == []


def test_oriental_header_copy_rejects_non_pingfang_token():
    css = ':root{--oriental-content-font:"Sky Heart Clear Serif SC"}.pkg{font-family:var(--oriental-content-font)}.oriental-header-copy{font:500 26px/1 var(--oriental-content-font)}'
    body = f'<svg><path d="{MODULE.ORIENTAL_HEADER_PATH}"/></svg><h3 class="oriental-header-copy">\u95e8店&amp;房型</h3>'
    violations = MODULE.validate_oriental_style(shell(body, css), css)
    assert any("header 文案必须使用 PingFang" in item for item in violations)


def test_oriental_e_header_splits_hanzi_and_number_fonts():
    css = ':root{--oriental-content-font:"Sky Heart Clear Serif SC"}.pkg{font-family:var(--oriental-content-font)}.tier__price .lab{font-family:"PingFang SC"}.tier__price .num{font-family:var(--oriental-content-font)}'
    body = f'<svg><path d="{MODULE.ORIENTAL_HEADER_PATH}"/></svg><div class="tier__header"><div class="tier__price"><span class="lab">1晚</span><span class="num">588</span></div></div>'
    assert MODULE.validate_oriental_style(shell(body, css), css) == []


def test_oriental_e_header_rejects_pingfang_price_number():
    css = ':root{--oriental-content-font:"Sky Heart Clear Serif SC"}.pkg{font-family:var(--oriental-content-font)}.tier__price .lab{font-family:"PingFang SC"}.tier__price .num{font-family:"PingFang SC"}'
    body = f'<svg><path d="{MODULE.ORIENTAL_HEADER_PATH}"/></svg><div class="tier__header"><div class="tier__price"><span class="lab">1晚</span><span class="num">588</span></div></div>'
    violations = MODULE.validate_oriental_style(shell(body, css), css)
    assert any("价格数字必须使用 Sky Heart" in item for item in violations)


def test_oriental_food_icon_counter_clockwise_90_passes():
    css = ':root{--oriental-content-font:"Sky Heart Clear Serif SC"}.pkg{font-family:var(--oriental-content-font)}.food-icon{transform:rotate(-45deg)}'
    body = f'<svg><path d="{MODULE.ORIENTAL_HEADER_PATH}"/></svg><div class="benefit__tag">食<img class="food-icon" data-benefit-icon="food" src="food.svg"></div>'
    assert MODULE.validate_oriental_style(shell(body, css), css) == []


def test_oriental_food_icon_wrong_rotation_fails():
    css = ':root{--oriental-content-font:"Sky Heart Clear Serif SC"}.pkg{font-family:var(--oriental-content-font)}.food-icon{transform:rotate(45deg)}'
    body = f'<svg><path d="{MODULE.ORIENTAL_HEADER_PATH}"/></svg><div class="benefit__tag">食<img class="food-icon" data-benefit-icon="food" src="food.svg"></div>'
    violations = MODULE.validate_oriental_style(shell(body, css), css)
    assert any("逆时针旋转 45°" in item for item in violations)


def test_oriental_n_family_is_registered_and_project_neutral():
    import json

    skill_root = Path(__file__).parents[1]
    manifest = json.loads((skill_root / "assets/oriental/manifest.json").read_text(encoding="utf-8"))
    assert manifest["verified_variants"]["N"] == "package-N-oriental.html"

    asset = skill_root / "assets/oriental/package-N-oriental.html"
    html = asset.read_text(encoding="utf-8")
    compact = "".join(html.split())
    assert MODULE.validate(asset) == []
    assert '.pkg-dense-head>div+div{border-left:0}' in compact
    assert '--oriental-title-font:"SongtiSC","STSong",serif' in compact
    assert 'font:70036px/1.2var(--oriental-title-font)' in compact
    assert '@media(max-width:789px)' in compact
    assert 'padding-inline:clamp(16px,3.8vw,30px)' in compact
    assert 'grid-template-columns:minmax(0,370fr)minmax(0,360fr)' in compact
    assert not any(token in html for token in ("听花堂", "花无双", "蝶语", "南轩", "218元", "2027年"))


def test_rule_hotel_entity_contract_passes_for_generic_and_oriental_tokens():
    html = '<span class="pkg-rule-hotel" data-rule-entity="hotel">示例甲店</span>'
    css = '.rule__key{color:var(--pkg-rule-key-color)}.pkg-rule-hotel{font-weight:700;color:var(--pkg-rule-key-color)}'
    assert MODULE.validate_rule_hotel_entity(html, css) == []


def test_rule_hotel_entity_contract_rejects_missing_semantics_and_style():
    html = '<span class="pkg-rule-hotel">示例甲店</span>'
    violations = MODULE.validate_rule_hotel_entity(html, '.pkg-rule-hotel{font-weight:400;color:#333}')
    assert len(violations) == 4


def test_oriental_benefit_dividers_and_play_icon_are_canonical():
    import json

    skill_root = Path(__file__).parents[1]
    manifest = json.loads((skill_root / "assets/oriental/manifest.json").read_text(encoding="utf-8"))
    assert manifest["components"]["play_icon"] == "components/oriental-benefit-play.svg"
    assert manifest["components"]["drink_icon"] == "components/oriental-benefit-drink.svg"
    assert (skill_root / "assets/oriental/components/oriental-benefit-play.svg").is_file()
    assert (skill_root / "assets/oriental/components/oriental-benefit-drink.svg").is_file()
    for asset in (
        skill_root / "assets/oriental/package-A-oriental.html",
        skill_root / "assets/oriental/package-B-oriental.html",
        skill_root / "assets/package-B-oriental.html",
    ):
        html = asset.read_text(encoding="utf-8")
        assert "width:630px" in html
        assert "width:550px" not in html


def test_oriental_e_family_is_registered_with_complete_components():
    import json

    skill_root = Path(__file__).parents[1]
    manifest = json.loads((skill_root / "assets/oriental/manifest.json").read_text(encoding="utf-8"))
    assert manifest["verified_variants"]["E"] == "package-E-oriental.html"
    html = (skill_root / "assets/oriental/package-E-oriental.html").read_text(encoding="utf-8")
    compact = "".join(html.split())
    for token in (
        'data-package-family="E-oriental"',
        'width:630px',
        'data-benefit-icon="food"',
        'data-benefit-icon="drink"',
        'data-benefit-icon="play"',
        'box-shadow:705px 0 0 var(--oriental-line)',
    ):
        assert "".join(token.split()) in compact
