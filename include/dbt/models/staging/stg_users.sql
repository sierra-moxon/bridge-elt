select
    id as user_id,
    name,
    username,
    email
from {{ source('raw_example', 'users') }}
