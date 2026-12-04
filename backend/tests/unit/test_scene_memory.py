from book_studio.studio.scene_memory import Scene, best_match, scenes_for

LIA, TOM = "lia", "tom"
EARLIER = [
    Scene("r1", frozenset({LIA})),
    Scene("r2", frozenset({LIA, TOM})),
    Scene("r3", frozenset({LIA, TOM})),
    Scene("r4", frozenset()),
]


def test_best_match_prefers_the_fullest_cast_then_the_earliest():
    assert best_match(frozenset({LIA, TOM}), EARLIER) == "r2"
    assert best_match(frozenset({"nino"}), EARLIER) is None


def test_scenes_add_the_previous_one_without_repeating():
    assert scenes_for(frozenset({LIA, TOM}), EARLIER) == ["r2", "r4"]
    assert scenes_for(frozenset({LIA}), EARLIER[:1]) == ["r1"]
    assert scenes_for(frozenset({LIA}), []) == []
