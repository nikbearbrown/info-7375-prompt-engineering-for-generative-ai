-- The table under test. Point it at another slice with:
--   dbt build --profiles-dir . --vars '{trips_file: ../data/heldout_clean.parquet}'
select * from read_parquet('{{ var("trips_file") }}')
