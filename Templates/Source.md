---
tags:
  - source
type:
author:
year:
url:
cover:
date_added: {{date}}
---

<!-- Optional cover image: add the file to your vault and uncomment, e.g. ![[cookbook-cover.jpg|200]] -->

> One line about this source, e.g. who it's from or why you keep it.

## Details

- **Type:** cookbook / website / family / magazine / other
- **Author or person:** 
- **Where to find it:** 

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
