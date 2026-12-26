SET client_min_messages = warning;
-- 第48章：グラフ market を作り直す。CSV は、AGE の決まりで /tmp/age に置く
SET search_path = ag_catalog, public;
SELECT drop_graph('market', true) FROM ag_graph WHERE name = 'market';
SELECT create_graph('market');
SELECT load_labels_from_file('market', x, x || '.csv', true, true)
  FROM unnest(ARRAY['Prefecture','Category','Seller','Buyer','Listing']) x;
SELECT load_edges_from_file('market', x, x || '.csv', true)
  FROM unnest(ARRAY['IN','LIVES_IN','LISTED','OF','BOUGHT']) x;
CREATE INDEX ON market."Seller"
  (agtype_access_operator(VARIADIC ARRAY[properties, '"__id__"'::agtype]));
CREATE INDEX ON market."Listing"
  (agtype_access_operator(VARIADIC ARRAY[properties, '"__id__"'::agtype]));
-- 探すサービスには、読む権限だけを渡す
GRANT USAGE ON SCHEMA ag_catalog, market TO search;
GRANT SELECT ON ALL TABLES IN SCHEMA ag_catalog, market TO search;
ANALYZE;
