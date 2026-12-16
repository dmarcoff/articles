-- The DMARC records of the October 2026 census (spf-dmarc-top-100k-domains-2026 in this repository) by how they
-- start, whether the record is the domain's own or one higher up, and the policy that applies to the domain.
-- Run on ClickHouse on 16 December 2026 with --param_scan_id=full-100k. The scanner and its table aren't published.
-- It reads the analyzed domains only: no timeout and no temporary DNS failure. The policy is worked out as in the
-- census's queries.sql: p of the domain's own record, sp of a record higher up. "misplaced" is a record found only
-- in the domain's own TXT records, with nothing at _dmarc. The output is version_tag.csv, in another order and
-- without the record count of the misplaced row, where the scan doesn't keep it.
WITH endsWith(domain, concat('.', dmarc_policy_domain)) AS higher_up,
     if(dmarc_p IN ('reject', 'quarantine', 'none') AND dmarc_sp IN ('reject', 'quarantine', 'none')
        AND higher_up, dmarc_sp, dmarc_p) AS applied
SELECT multiIf(dmarc_p = 'unknown', 'misplaced',
               extract(dmarc_record, '^\\s*([vV]\\s*=\\s*[A-Za-z0-9]+)')) AS record_start,
       if(higher_up, 'higher up', 'own') AS record,
       multiIf(dmarc_p = 'unknown', '', applied IN ('reject', 'quarantine', 'none'), applied, 'malformed') AS policy,
       count() AS domains,
       uniqExact(dmarc_policy_domain) AS records
FROM domain_scan_results FINAL
WHERE scan_id = {scan_id:String} AND timed_out = 0 AND temp_failure = 0 AND dmarc_record != ''
GROUP BY record_start, record, policy
ORDER BY record_start, record, policy;
