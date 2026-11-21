SELECT reason, COUNT(*) AS quarantined_records
FROM quarantine GROUP BY reason ORDER BY quarantined_records DESC, reason;
