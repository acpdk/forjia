from forjia import yamlio

DOC = """\
game:
  name: lantern-keeper   # comment
  pitch: "A keeper: defends the coast"
  targets: [windows, linux]
  gpu: {vendor: nvidia, vram_gb: 8}
  version: "4.8"
  ratio: 0.5
  online: false
list:
  - plain
  - name: x
    tags: [a, b]
  - [1, 2]
text: >
  folded
  lines
empty:
"""


def test_subset_parser_reads_the_supported_features():
    data = yamlio.parse_subset(DOC)
    assert data["game"]["targets"] == ["windows", "linux"]
    assert data["game"]["gpu"] == {"vendor": "nvidia", "vram_gb": 8}
    assert data["game"]["version"] == "4.8"
    assert data["game"]["pitch"] == "A keeper: defends the coast"
    assert data["game"]["online"] is False
    assert data["list"] == ["plain", {"name": "x", "tags": ["a", "b"]}, [1, 2]]
    assert data["text"] == "folded lines\n"
    assert data["empty"] is None


def test_writer_round_trips_through_the_subset_parser():
    data = yamlio.parse_subset(DOC)
    assert yamlio.parse_subset(yamlio.dumps(data)) == data


def test_writer_quotes_ambiguous_strings():
    out = yamlio.dumps({"v": "4.8", "b": "yes", "u": "https://x.org/a#b"})
    assert yamlio.parse_subset(out) == {"v": "4.8", "b": "yes", "u": "https://x.org/a#b"}
