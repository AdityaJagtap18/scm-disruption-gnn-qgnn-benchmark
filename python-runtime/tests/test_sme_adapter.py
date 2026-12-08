import os
from unittest.mock import patch

import pytest

from app.adapters import sme_adapter


def test_get_regional_risk_table_reads_the_real_calibration_file():
    rows = sme_adapter.get_regional_risk_table()
    assert len(rows) > 0
    assert "country" in rows[0]
    assert "geopolitical_risk" in rows[0]
    assert "trade_risk" in rows[0]


def test_get_regional_risk_table_rejects_missing_file():
    with patch.object(sme_adapter, "REGION_RISK_TABLE_PATH", "/not/a/real/path.csv"):
        with pytest.raises(sme_adapter.SmeAdapterError):
            sme_adapter.get_regional_risk_table()
