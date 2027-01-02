export const sqlProjectionExperiments={
  "kinetic.sql.extension.014.v3": {
    "engine": "sqlProjection014",
    "title": "Column aliases",
    "predictionLabel": "Predict the query result shown in the worked example",
    "resultLabel": "Result",
    "fields": [
      {
        "key": "state",
        "label": "alias",
        "initial": "net",
        "help": "Use a simple SQL identifier for the output column; original column amount remains unchanged."
      }
    ]
  },
  "kinetic.sql.extension.015.v3": {
    "engine": "sqlProjection015",
    "title": "Arithmetic projections",
    "predictionLabel": "Predict the query result shown in the worked example",
    "resultLabel": "Result",
    "fields": [
      {
        "key": "state",
        "label": "price,quantity",
        "initial": "12,3",
        "help": "Enter two integer or NULL values separated by comma."
      }
    ]
  },
  "kinetic.sql.extension.016.v3": {
    "engine": "sqlProjection016",
    "title": "Conditional projections",
    "predictionLabel": "Predict the query result shown in the worked example",
    "resultLabel": "Result",
    "fields": [
      {
        "key": "state",
        "label": "score",
        "initial": "75",
        "help": "Enter integer or NULL. CASE WHEN score >= 90 THEN high WHEN score >= 60 THEN pass ELSE other."
      }
    ]
  },
  "kinetic.sql.extension.017.v3": {
    "engine": "sqlProjection017",
    "title": "Null fallback projection",
    "predictionLabel": "Predict the query result shown in the worked example",
    "resultLabel": "Result",
    "fields": [
      {
        "key": "state",
        "label": "arguments",
        "initial": "NULL,0,5",
        "help": "Enter comma-separated integers or NULL, in evaluation order."
      }
    ]
  },
  "kinetic.sql.extension.018.v3": {
    "engine": "sqlProjection018",
    "title": "Inclusive range predicate",
    "predictionLabel": "Predict the query result shown in the worked example",
    "resultLabel": "Result",
    "fields": [
      {
        "key": "state",
        "label": "value,low,high",
        "initial": "10,10,20",
        "help": "Enter three integer or NULL values. BETWEEN is inclusive, equivalent to >= low AND <= high."
      }
    ]
  },
  "kinetic.sql.extension.019.v3": {
    "engine": "sqlProjection019",
    "title": "Finite-list membership",
    "predictionLabel": "Predict the query result shown in the worked example",
    "resultLabel": "Result",
    "fields": [
      {
        "key": "state",
        "label": "value,list items",
        "initial": "3,1,NULL,2",
        "help": "First value followed by 1–11 list members; integers or NULL."
      }
    ]
  },
  "kinetic.sql.extension.020.v3": {
    "engine": "sqlProjection020",
    "title": "Pattern wildcard predicate",
    "predictionLabel": "Predict the query result shown in the worked example",
    "resultLabel": "Result",
    "fields": [
      {
        "key": "state",
        "label": "text,pattern",
        "initial": "Ada,A_a",
        "help": "Enter text and pattern separated by comma. Case-sensitive LIKE, % and _ wildcards; no escape character in fixture."
      }
    ]
  },
  "kinetic.sql.extension.021.v3": {
    "engine": "sqlProjection021",
    "title": "Explicit absence predicate",
    "predictionLabel": "Predict the query result shown in the worked example",
    "resultLabel": "Result",
    "fields": [
      {
        "key": "state",
        "label": "value",
        "initial": "NULL",
        "help": "Enter integer or NULL; compare IS NULL and = NULL."
      }
    ]
  },
  "kinetic.sql.extension.022.v3": {
    "engine": "sqlProjection022",
    "title": "Conjunction of predicates",
    "predictionLabel": "Predict the query result shown in the worked example",
    "resultLabel": "Result",
    "fields": [
      {
        "key": "state",
        "label": "truth values",
        "initial": "TRUE,UNKNOWN",
        "help": "Enter TRUE, FALSE or UNKNOWN for both operands."
      }
    ]
  },
  "kinetic.sql.extension.023.v3": {
    "engine": "sqlProjection023",
    "title": "Alternative predicates",
    "predictionLabel": "Predict the query result shown in the worked example",
    "resultLabel": "Result",
    "fields": [
      {
        "key": "state",
        "label": "truth values",
        "initial": "FALSE,UNKNOWN",
        "help": "Enter TRUE, FALSE or UNKNOWN for both operands."
      }
    ]
  },
  "kinetic.sql.extension.024.v3": {
    "engine": "sqlProjection024",
    "title": "Negation of unknown",
    "predictionLabel": "Predict the query result shown in the worked example",
    "resultLabel": "Result",
    "fields": [
      {
        "key": "state",
        "label": "truth value",
        "initial": "UNKNOWN",
        "help": "Enter TRUE, FALSE or UNKNOWN."
      }
    ]
  },
  "kinetic.sql.extension.025.v3": {
    "engine": "sqlProjection025",
    "title": "Control logical precedence",
    "predictionLabel": "Predict the query result shown in the worked example",
    "resultLabel": "Result",
    "fields": [
      {
        "key": "state",
        "label": "truth values",
        "initial": "TRUE,FALSE,FALSE",
        "help": "Enter A,B,C as TRUE/FALSE/UNKNOWN. Compare A OR B AND C with (A OR B) AND C."
      }
    ]
  },
  "kinetic.sql.extension.026.v3": {
    "engine": "sqlProjection026",
    "title": "Descending sort",
    "predictionLabel": "Predict the query result shown in the worked example",
    "resultLabel": "Result",
    "fields": [
      {
        "key": "state",
        "label": "values",
        "initial": "3,9,1,3",
        "help": "Enter 1–12 non-null integer values; DESC numeric."
      }
    ]
  },
  "kinetic.sql.extension.027.v3": {
    "engine": "sqlProjection027",
    "title": "Resolve ties with secondary sort",
    "predictionLabel": "Predict the query result shown in the worked example",
    "resultLabel": "Result",
    "fields": [
      {
        "key": "state",
        "label": "id:score",
        "initial": "3:90,1:90,2:50",
        "help": "Enter distinct numeric IDs and scores. ORDER BY score DESC, id ASC."
      }
    ]
  },
  "kinetic.sql.extension.028.v3": {
    "engine": "sqlProjection028",
    "title": "Explicit null placement",
    "predictionLabel": "Predict the query result shown in the worked example",
    "resultLabel": "Result",
    "fields": [
      {
        "key": "state",
        "label": "values",
        "initial": "NULL,3,1,NULL",
        "help": "Enter integers or NULL. ORDER BY value ASC NULLS LAST."
      }
    ]
  },
  "kinetic.sql.extension.029.v3": {
    "engine": "sqlProjection029",
    "title": "Sort by projection alias",
    "predictionLabel": "Predict the query result shown in the worked example",
    "resultLabel": "Result",
    "fields": [
      {
        "key": "state",
        "label": "id:price",
        "initial": "3:12,1:30,2:20",
        "help": "Enter unique IDs and prices. Alias price*2 AS total; ORDER BY total DESC,id."
      }
    ]
  },
  "kinetic.sql.extension.030.v3": {
    "engine": "sqlProjection030",
    "title": "Bound result row count",
    "predictionLabel": "Predict the query result shown in the worked example",
    "resultLabel": "Result",
    "fields": [
      {
        "key": "state",
        "label": "limit;values",
        "initial": "2;5,1,3",
        "help": "Enter limit 0–12; then integer IDs. ORDER BY id ASC FETCH FIRST n ROWS ONLY."
      }
    ]
  },
  "kinetic.sql.extension.031.v3": {
    "engine": "sqlProjection031",
    "title": "Skip ordered result prefix",
    "predictionLabel": "Predict the query result shown in the worked example",
    "resultLabel": "Result",
    "fields": [
      {
        "key": "state",
        "label": "offset;values",
        "initial": "2;5,1,3,8",
        "help": "Enter offset 0–12; then integer IDs (ascending sort)."
      }
    ]
  },
  "kinetic.sql.extension.032.v3": {
    "engine": "sqlProjection032",
    "title": "Keyset pagination",
    "predictionLabel": "Predict the query result shown in the worked example",
    "resultLabel": "Result",
    "fields": [
      {
        "key": "state",
        "label": "last id;ids",
        "initial": "3;1,2,3,5,8",
        "help": "Enter last ID; then distinct integer IDs. Next page of two in ascending order."
      }
    ]
  },
  "kinetic.sql.extension.033.v3": {
    "engine": "sqlProjection033",
    "title": "Include cutoff ties",
    "predictionLabel": "Predict the query result shown in the worked example",
    "resultLabel": "Result",
    "fields": [
      {
        "key": "state",
        "label": "limit;values",
        "initial": "2;9,8,8,5",
        "help": "Enter positive limit 1–12; integer scores; ORDER BY score DESC FETCH FIRST n ROWS WITH TIES."
      }
    ]
  },
  "kinetic.sql.extension.034.v3": {
    "engine": "sqlProjection034",
    "title": "Count all rows including missing values",
    "predictionLabel": "Predict the query result shown in the worked example",
    "resultLabel": "Result",
    "fields": [
      {
        "key": "state",
        "label": "values",
        "initial": "1,NULL,1,3",
        "help": "Enter integer or NULL rows; empty input represents no rows."
      }
    ]
  },
  "kinetic.sql.extension.035.v3": {
    "engine": "sqlProjection035",
    "title": "Count non-null expressions",
    "predictionLabel": "Predict the query result shown in the worked example",
    "resultLabel": "Result",
    "fields": [
      {
        "key": "state",
        "label": "values",
        "initial": "1,NULL,1,3",
        "help": "Enter integer or NULL rows; repeats count; empty input is allowed."
      }
    ]
  },
  "kinetic.sql.extension.036.v3": {
    "engine": "sqlProjection036",
    "title": "Count distinct observed values",
    "predictionLabel": "Predict the query result shown in the worked example",
    "resultLabel": "Result",
    "fields": [
      {
        "key": "state",
        "label": "values",
        "initial": "1,NULL,1,3",
        "help": "Enter integer or NULL rows; distinct excludes NULL; empty input allowed."
      }
    ]
  },
  "kinetic.sql.extension.037.v3": {
    "engine": "sqlProjection037",
    "title": "Sum ignores NULL",
    "predictionLabel": "Predict the query result shown in the worked example",
    "resultLabel": "Result",
    "fields": [
      {
        "key": "state",
        "label": "values",
        "initial": "1,NULL,3",
        "help": "Enter integer or NULL rows; empty and all-NULL input permitted."
      }
    ]
  },
  "kinetic.sql.extension.038.v3": {
    "engine": "sqlProjection038",
    "title": "Average ignores NULL",
    "predictionLabel": "Predict the query result shown in the worked example",
    "resultLabel": "Result",
    "fields": [
      {
        "key": "state",
        "label": "values",
        "initial": "2,NULL,6",
        "help": "Enter integer or NULL rows. AVG divides by observed count."
      }
    ]
  },
  "kinetic.sql.extension.039.v3": {
    "engine": "sqlProjection039",
    "title": "Minimum observed value",
    "predictionLabel": "Predict the query result shown in the worked example",
    "resultLabel": "Result",
    "fields": [
      {
        "key": "state",
        "label": "values",
        "initial": "2,NULL,-1",
        "help": "Enter integer or NULL rows."
      }
    ]
  },
  "kinetic.sql.extension.040.v3": {
    "engine": "sqlProjection040",
    "title": "Maximum observed value",
    "predictionLabel": "Predict the query result shown in the worked example",
    "resultLabel": "Result",
    "fields": [
      {
        "key": "state",
        "label": "values",
        "initial": "2,NULL,6",
        "help": "Enter integer or NULL rows. MAX returns one scalar, not a selected record."
      }
    ]
  },
  "kinetic.sql.extension.041.v3": {
    "engine": "sqlProjection041",
    "title": "Empty aggregate fallback",
    "predictionLabel": "Predict the query result shown in the worked example",
    "resultLabel": "Result",
    "fields": [
      {
        "key": "state",
        "label": "values",
        "initial": "",
        "help": "Enter integers or NULL, or leave blank. COALESCE(SUM(value),0)."
      }
    ]
  },
  "kinetic.sql.extension.042.v3": {
    "engine": "sqlProjection042",
    "title": "Filter group count",
    "predictionLabel": "Predict the query result shown in the worked example",
    "resultLabel": "Result",
    "fields": [
      {
        "key": "state",
        "label": "threshold;group:value",
        "initial": "2;A:1,A:NULL,B:4",
        "help": "Enter integer threshold; group:value rows, value integer or NULL. HAVING COUNT(*) >= threshold."
      }
    ]
  },
  "kinetic.sql.extension.043.v3": {
    "engine": "sqlProjection043",
    "title": "Filter group total",
    "predictionLabel": "Predict the query result shown in the worked example",
    "resultLabel": "Result",
    "fields": [
      {
        "key": "state",
        "label": "threshold;group:value",
        "initial": "5;A:1,A:4,B:NULL,C:8",
        "help": "Enter integer threshold; group:value rows. HAVING SUM(value) >= threshold."
      }
    ]
  },
  "kinetic.sql.extension.044.v3": {
    "engine": "sqlProjection044",
    "title": "Filter group average",
    "predictionLabel": "Predict the query result shown in the worked example",
    "resultLabel": "Result",
    "fields": [
      {
        "key": "state",
        "label": "threshold;group:value",
        "initial": "3;A:1,A:5,B:NULL,C:2",
        "help": "Enter integer threshold; group:value rows. HAVING AVG(value) >= threshold."
      }
    ]
  },
  "kinetic.sql.extension.045.v3": {
    "engine": "sqlProjection045",
    "title": "Pre-filter aggregation inputs",
    "predictionLabel": "Predict the query result shown in the worked example",
    "resultLabel": "Result",
    "fields": [
      {
        "key": "state",
        "label": "minimum;group:value",
        "initial": "3;A:1,A:5,B:NULL,C:2",
        "help": "Enter integer minimum; group:value rows. WHERE value >= minimum before GROUP BY; predict number of surviving groups."
      }
    ]
  }
};
