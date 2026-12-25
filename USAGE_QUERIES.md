# Reading usage in Application Insights

Azure portal → the Application Insights resource → **Logs**, then paste a query.
Set the time range at the top. Data is kept for 90 days by default.

Visits and page views per day:

```kusto
customEvents
| where name == "page_view"
| summarize Visits = dcount(tostring(customDimensions.visitId)), PageViews = count() by bin(timestamp, 1d)
| order by timestamp asc
```

Where visits came from:

```kusto
customEvents
| where name == "page_view"
| extend From = coalesce(tostring(customDimensions.source), tostring(customDimensions.referrer))
| where isnotempty(From)
| summarize Visits = dcount(tostring(customDimensions.visitId)) by From
| order by Visits desc
```

Questions asked, with the ones that had no direct answer first:

```kusto
customEvents
| where name == "search"
| extend Question = tostring(customDimensions.question), Status = tostring(customDimensions.searchStatus)
| summarize Asked = count() by Question, Answered = Status in ("answered", "qa_match")
| order by Answered asc, Asked desc
```

Top pages:

```kusto
customEvents
| where name == "page_view"
| summarize Views = count() by Page = tostring(customDimensions.path)
| top 30 by Views
```
