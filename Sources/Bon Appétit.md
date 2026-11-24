---
tags:
  - source
type: Magazine
author:
year:
url:
cover:
date_added: 11-23-2026
---

<!-- Optional cover image: add the file to your vault and uncomment, e.g. ![[cookbook-cover.jpg|200]] -->

> We were subscribed to Bon Appétit for many years and clipped many recipes from it.
## Recipes from this source

```base
filters:
  and:
    - file.hasLink(this.file)
    - file.hasTag("recipe")
views:
  - type: table
    name: Recipes
    order:
      - file.name
      - meal
      - rating
      - total_time
```

## Notes

-
