-- Mart: an analytics-ready table built from staging models via ref().
select
    u.user_id,
    u.username,
    count(p.post_id) as post_count
from {{ ref('stg_users') }} as u
left join {{ ref('stg_posts') }} as p on p.user_id = u.user_id
group by u.user_id, u.username
