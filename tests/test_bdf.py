#!/usr/bin/env python3
"""Pin the board data in bdf/ to the JIDU factory files.

The board data decides how much power each radio may transmit. These tests
fail if a file changes, so a power-modified ("unlocked") file can't be merged
by accident. Reference hashes are of Jio's own files in the router's 0:BDF
partition (IPQ9574/bdwlan.b30 v2.3, qcn9000/bdwlan.bb7 v2.1).

Run: python3 -I -m unittest discover -s tests
"""
import hashlib, os, struct, unittest

BDF = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "bdf")
SKUS = ["6111", "6411", "6611", "6711", "6811", "6911"]

# sha256 of the stock Jio board data blobs, read from a JIDU6911's 0:BDF partition
STOCK_6911_IPQ9574 = "2a02d1ef6fe21d59db8c06e41e174b164858d8f125849ada23065ebff21030ae"
STOCK_6911_QCN9074 = "e242e3b9af1d1200529b82f0180d094f83c9f0d1381c0b20a9626383afa246bf"


def boards(path):
    """Return {board name: data} for an ath11k board-2.bin container."""
    b = open(path, "rb").read()
    magic = b"QCA-ATH11K-BOARD\0"
    assert b.startswith(magic), path

    def ies(buf, off, end):
        while off + 8 <= end:
            i, n = struct.unpack_from("<II", buf, off)
            off += 8
            yield i, buf[off:off + n]
            off += (n + 3) & ~3

    out = {}
    for i, ie in ies(b, (len(magic) + 3) & ~3, len(b)):
        if i != 0:
            continue
        name = data = None
        for si, sd in ies(ie, 0, len(ie)):
            if si == 0:
                name = sd.decode()
            elif si == 1:
                data = sd
        assert name not in out, "duplicate board name %s in %s" % (name, path)
        out[name] = data
    return out


def sha(b):
    return hashlib.sha256(b).hexdigest()


class BoardData(unittest.TestCase):
    def test_ipq9574_per_sku_files_identical(self):
        ref = open(os.path.join(BDF, "board-jiorouter_ax6000-jidu6j11.ipq9574"), "rb").read()
        for s in SKUS:
            f = os.path.join(BDF, "board-jiorouter_ax6000-jidu%s.ipq9574" % s)
            self.assertEqual(open(f, "rb").read(), ref, f)

    def test_ipq9574_6911_is_stock(self):
        b = boards(os.path.join(BDF, "board-jiorouter_ax6000-jidu6911.ipq9574"))
        name = "bus=ahb,qmi-chip-id=0,qmi-board-id=255,variant=JIDU6911"
        self.assertEqual(sha(b[name]), STOCK_6911_IPQ9574)

    def test_qcn9074_6911_is_stock(self):
        b = boards(os.path.join(BDF, "board-jiorouter_ax6000-jidu6911.qcn9074"))
        name = "bus=pci,qmi-chip-id=0,qmi-board-id=255,variant=JIDU6911"
        self.assertEqual(sha(b[name]), STOCK_6911_QCN9074)
        # generic fallback entries must stay present for the driver's fallback lookup
        self.assertIn("bus=pci,qmi-chip-id=0,qmi-board-id=255", b)

    def test_no_unexpected_qcn9074_files(self):
        # only SKUs whose stock 5 GHz data was read from real hardware get a file
        extra = [f for f in os.listdir(BDF) if f.endswith(".qcn9074")
                 and f != "board-jiorouter_ax6000-jidu6911.qcn9074"]
        self.assertEqual(extra, [])


if __name__ == "__main__":
    unittest.main()
