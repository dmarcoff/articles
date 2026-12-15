-- Queries for the study, ClickHouse, read-only, on the same scan as the census in ../spf-dmarc-top-100k-domains-2026:
-- `full-100k`, Tranco W3ZV9, DNS on 27 October 2026, 20:48 to 21:10 UTC. The scanner and its tables aren't published,
-- and neither is the per-domain output of the first two queries. {lo} and {hi} are rank bounds.

-- 1. One TAB-separated line per domain, run in pages by rank. The tables in data/ are counted from it, with two additions made
--    outside SQL: the sp of an inherited DMARC record in place of its p, and the dkim_* columns, which come from the DNS lookups
--    of 15 December 2026.
--    ms_direct   : the domain's own record has include: of spf.protection.outlook.com
--    ms_nested   : the host is in the evaluated include/redirect tree, but not in the record itself
--                  (the tree stops at an `all` mechanism, as RFC 7208 evaluation does)
--    ms_text_only: the host name is in the record text but not in the evaluated tree
--    ms_ranges   : no include, but Microsoft's 40.107.0.0/16 is listed as ip4
WITH r AS (
  SELECT *,
    JSONExtractRaw(raw, 'spf', 'parsed', 'parts') AS tree,
    arrayExists(i -> lower(trim(TRAILING '.' FROM i)) = 'spf.protection.outlook.com', spf_includes) AS direct,
    positionCaseInsensitive(tree, '"includeDomain":"spf.protection.outlook.com') > 0 AS in_tree
  FROM domain_scan_results FINAL
  WHERE scan_id = 'full-100k' AND rank BETWEEN {lo} AND {hi}
)
SELECT concatWithSeparator('\t',
    toString(rank), domain,
    toString(toUInt8(timed_out = 0 AND temp_failure = 0)),                     -- answered
    toString(toUInt8(direct AND in_tree)),                                     -- ms_direct
    toString(toUInt8(in_tree AND NOT direct)),                                 -- ms_nested
    toString(toUInt8(NOT in_tree AND positionCaseInsensitive(spf_record, 'spf.protection.outlook.com') > 0)), -- ms_text_only
    toString(toUInt8(NOT in_tree AND position(tree, 'ip4:40.107.0.0/16') > 0)), -- ms_ranges
    toString(spf_records), spf_evaluation, spf_permerror_scope, spf_all, toString(spf_lookups),
    multiIf(dmarc_record = '' OR dmarc_p = 'unknown', 'no record',
            dmarc_p IN ('none', 'quarantine', 'reject'), dmarc_p, 'invalid'),  -- dmarc_policy
    if(dmarc_p = 'unknown', '', dmarc_sp), if(dmarc_p = 'unknown', '', dmarc_np),
    toString(toUInt8(dmarc_p != 'unknown' AND length(dmarc_rua) > 0)),         -- dmarc_has_rua
    toString(toUInt8(match(lower(dmarc_record), '(^|;)\\s*pct\\s*='))),        -- dmarc_has_pct
    if(dmarc_record = '' OR dmarc_p = 'unknown', '', dmarc_policy_domain),
    if(dmarc_record = '' OR dmarc_p = 'unknown', '', toString(dmarc_policy_source)),
    toString(toUInt8(arrayExists(h -> match(lower(h), '(^|\\.)mail\\.(protection|eo)\\.outlook\\.com\\.?$|\\.mx\\.microsoft\\.?$'), mx_hosts))), -- mx_m365
    toString(toUInt8(length(mx_hosts) > 0 AND mx_null = 0))                    -- has_mx
  ) AS r
FROM r ORDER BY rank;

-- 2. Trees with the Microsoft include where some include has a qualifier other than "+". We read the 26 records by hand
--    to find the domains that reach Microsoft 365 only through "?": two, and one of them sets it on the Microsoft include itself.
SELECT rank, domain, dmarc_p, spf_record
FROM domain_scan_results FINAL
WHERE scan_id = 'full-100k'
  AND positionCaseInsensitive(JSONExtractRaw(raw, 'spf', 'parsed', 'parts'), '"includeDomain":"spf.protection.outlook.com') > 0
  AND (match(lower(JSONExtractRaw(raw, 'spf', 'parsed', 'parts')), '[?~-]include:') OR match(lower(spf_record), '[?~-]include:'))
ORDER BY rank;

-- 3. DMARC test mode (t=y) among domains with Microsoft 365 in SPF: one with p=reject, two with p=quarantine.
SELECT dmarc_p, count() AS domains, countIf(match(lower(dmarc_record), ';\\s*t\\s*=\\s*y')) AS test_mode
FROM domain_scan_results FINAL
WHERE scan_id = 'full-100k' AND timed_out = 0 AND temp_failure = 0 AND dmarc_record != ''
  AND positionCaseInsensitive(JSONExtractRaw(raw, 'spf', 'parsed', 'parts'), '"includeDomain":"spf.protection.outlook.com') > 0
GROUP BY dmarc_p ORDER BY domains DESC;
