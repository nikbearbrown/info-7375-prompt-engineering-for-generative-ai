"""Mutation check for checks/validate_packet.py, checks/packet_links.py and
checks/claim_graph.py: switch off one rule at a time in a temporary copy of the JS5 folder,
rerun that check's tests, and report whether any test failed ("caught") or none did
("SURVIVED"). The real files are never changed.

Usage, from the JS5 folder:  python3 -B evidence/test-runs/mutate_checks.py"""

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

MUTATIONS = {
    ("checks/validate_packet.py", "tests.test_validate_packet"): {
        "no code-block handling": ("if _FENCE.match(line):", "if False:"),
        "same level is not a sibling": ("following[0] <= item[0]", "following[0] < item[0]"),
        "end of file is not empty": ('following == "end" or ', ""),
        "no length check": ("< MINIMUM_CHARACTERS", "< 0"),
        "no outside-the-packet check": ("if not path.resolve().is_relative_to(root):", "if False:"),
        "extra arguments accepted": ("if len(argv) != 2 or not Path(argv[1]).is_dir():",
                                     "if not Path(argv[1]).is_dir():"),
        "missing folder accepted": ("if len(argv) != 2 or not Path(argv[1]).is_dir():", "if len(argv) != 2:"),
    },
    ("checks/claim_graph.py", "tests.test_claim_graph"): {
        "no missing-file check": ("if not path.is_file():", "if False:"),
        "no sha256 check": ('if hashlib.sha256(data).hexdigest() != record["sha256"]:', "if False:"),
        "gzip not opened": ('gzip.decompress(data) if path.name.endswith(".gz") else data', "data"),
        "index past the end not caught": ("except (IndexError, KeyError, TypeError):",
                                          "except (KeyError, TypeError):"),
        "missing key not caught": ("except (IndexError, KeyError, TypeError):", "except (IndexError, TypeError):"),
        "step into a value not caught": ("except (IndexError, KeyError, TypeError):",
                                         "except (IndexError, KeyError):"),
        "value not compared": ('if value != record["value"]:', "if False:"),
        "claim text not checked": ('elif not _states(claim["claim"], value):', "elif False:"),
        "thousands commas kept": ('token.replace(",", "")', "token"),
        "digits inside names count": (r'_NUMBER = re.compile(r"(?<!\w)\d[\d,]*(?:\.\d+)?")',
                                      r'_NUMBER = re.compile(r"\d[\d,]*(?:\.\d+)?")'),
        "decimals split": (r'_NUMBER = re.compile(r"(?<!\w)\d[\d,]*(?:\.\d+)?")',
                           r'_NUMBER = re.compile(r"(?<!\w)\d[\d,]*")'),
        "floats read in binary": ("Decimal(str(value))", "Decimal(value)"),
        "words not checked": (r'return re.search(rf"(?<!\w){re.escape(value)}(?!\w)", claim) is not None',
                              "return True"),
        "words matched at any start": (r'rf"(?<!\w){re.escape(value)}(?!\w)"', r'rf"{re.escape(value)}(?!\w)"'),
        "words matched at any end": (r'rf"(?<!\w){re.escape(value)}(?!\w)"', r'rf"(?<!\w){re.escape(value)}"'),
        "length not counted": ("            value = len(value)", "            pass"),
        "phrase not checked": ('if record["contains"] not in _squash(data.decode("utf-8")):', "if False:"),
        "record line breaks kept": ('_squash(data.decode("utf-8"))', 'data.decode("utf-8")'),
        "report not checked": ('if claim["claim"] not in _squash(report_text):', "if False:"),
        "report line breaks kept": ("_squash(report_text)", "report_text"),
        "no records accepted": ('return [("UNSUPPORTED", "lists no record")]', "return []"),
        "problems counted, not claims": ("unsupported += bool(found_problems)", "unsupported += len(found_problems)"),
        "one graph file not required": ("if len(paths) != 1:", "if False:"),
        "unparsable graph not caught": ("except (ValueError, KeyError, TypeError, OSError):",
                                        "except (KeyError, TypeError, OSError):"),
        "graph without claims not caught": ("except (ValueError, KeyError, TypeError, OSError):",
                                            "except (ValueError, TypeError, OSError):"),
        "graph not an object not caught": ("except (ValueError, KeyError, TypeError, OSError):",
                                           "except (ValueError, KeyError, OSError):"),
        "missing report not caught": ("except (ValueError, KeyError, TypeError, OSError):",
                                      "except (ValueError, KeyError, TypeError):"),
        "Mermaid not drawn": ('draw = "--mermaid" in argv[1:]', "draw = False"),
        "Mermaid quotes unescaped": ("return text.replace('\"', \"#quot;\")", "return text"),
        "Mermaid record quotes unescaped": ('label = _mermaid_label(record["path"] + "<br>" + detail)',
                                            'label = record["path"] + "<br>" + detail'),
        "Mermaid phrase label lost": ('detail = f"contains {record[\'contains\']}"', 'detail = ""'),
        "Mermaid count label lost": ('counted = " (count)" if record.get("measure") == "length" else ""', 'counted = ""'),
        "Mermaid unsupported not marked": ('lines.append(f"  class {cid} unsupported")', "pass"),
        "Mermaid dashed style undefined": ('lines.append("  classDef unsupported stroke-dasharray: 5 5")', "pass"),
    },
    ("checks/packet_links.py", "tests.test_packet_links"): {
        "no same-document anchors": ('if target.startswith("#"):', "if False:"),
        "branches count as pinned": ("if not _COMMIT.match(ref):", "if False:"),
        "any repository accepted": ('if f"{owner}/{repo}" not in remotes:', "if False:"),
        "git show failure ignored": ("if shown.returncode != 0:", "if False:"),
        "web links read as paths": ('if "://" in target:', "if False:"),
        "links may leave the folder": ("if not path.is_relative_to(root):", "if False:"),
        "anchor kept on file links": ('target.split("#")[0]).resolve()', "target).resolve()"),
        "empty phrase accepted": ("if not _squash(says):", "if False:"),
        "unrecorded links accepted": ("if (doc, target) not in recorded:", "if False:"),
        "stale entries accepted": ("if (doc, target) not in linked:", "if False:"),
        "whitespace not collapsed": ("elif _squash(says) not in _squash(text):", "elif says not in text:"),
        "extra arguments accepted": ("if len(argv) != 2 or not Path(argv[1]).is_dir():",
                                     "if not Path(argv[1]).is_dir():"),
        "missing folder accepted": ("if len(argv) != 2 or not Path(argv[1]).is_dir():", "if len(argv) != 2:"),
    },
}


def main():
    survived = 0
    for (script, tests), changes in MUTATIONS.items():
        source = (ROOT / script).read_text(encoding="utf-8")
        print(script)
        for label, (old, new) in changes.items():
            if source.count(old) != 1:
                print(f"  {label:34} -> could not apply (the code changed)")
                survived += 1
                continue
            with tempfile.TemporaryDirectory() as tmp:
                copy = Path(tmp) / "js5"
                shutil.copytree(ROOT, copy, ignore=shutil.ignore_patterns("runs", "replay", "__pycache__"))
                (copy / script).write_text(source.replace(old, new), encoding="utf-8")
                done = subprocess.run([sys.executable, "-B", "-m", "unittest", tests],
                                      cwd=copy, capture_output=True, text=True)
            caught = done.returncode != 0
            survived += not caught
            print(f"  {label:34} -> {'caught' if caught else 'SURVIVED'}")
    return 1 if survived else 0


if __name__ == "__main__":
    sys.exit(main())
