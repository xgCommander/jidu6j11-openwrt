#!/usr/bin/env python3
"""Unit tests for the board-2.bin parser in scripts/validate-image.py (no images needed)."""
import importlib.util, os, struct, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("vi", os.path.join(HERE, "..", "scripts", "validate-image.py"))
vi = importlib.util.module_from_spec(spec)
spec.loader.exec_module(vi)


def ie(i, data):
    return struct.pack("<II", i, len(data)) + data + b"\0" * (-len(data) % 4)


def board(name, data=b"\x01\x02\x03"):
    return ie(0, ie(0, name.encode()) + ie(1, data))


MAGIC = b"QCA-ATH11K-BOARD\0" + b"\0" * 3


class T(unittest.TestCase):
    def test_names(self):
        buf = MAGIC + board("bus=pci,qmi-chip-id=0,qmi-board-id=255") + \
            board("bus=pci,qmi-chip-id=0,qmi-board-id=255,variant=JIDU6911") + ie(1, b"regdb")
        self.assertEqual(vi.board_names(buf), ["bus=pci,qmi-chip-id=0,qmi-board-id=255",
                                               "bus=pci,qmi-chip-id=0,qmi-board-id=255,variant=JIDU6911"])

    def test_bad_magic(self):
        with self.assertRaises(ValueError):
            vi.board_names(b"QCA-ATH10K-BOARD\0\0\0\0")

    def test_truncated(self):
        with self.assertRaises(ValueError):
            vi.board_names(MAGIC + board("bus=ahb")[:-4])


if __name__ == "__main__":
    unittest.main()
