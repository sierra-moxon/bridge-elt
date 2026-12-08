-- Staging: light cleanup of raw data, one model per source table.
select
    id as post_id,
    user_id,
    title,
    body
from {{ source('raw_example', 'posts') }}
