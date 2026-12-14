// =====================================================================
// Power Query (M) for the FP&A dashboard.
// In Power BI Desktop: Home > Transform data > New Source > Blank query > Advanced editor.
// Create one query per block below, named exactly as shown (dim_date, dim_account, ...).
// First create a parameter called DataFolder (Manage parameters > New) pointing at the
// repo's /data folder, e.g. C:\Users\you\fpa-performance-dashboard\data\
// =====================================================================

// ---------- query: dim_date ----------
let
    Source  = Csv.Document(File.Contents(DataFolder & "dim_date.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed   = Table.TransformColumnTypes(Headers, {
                {"date", type date}, {"year", Int64.Type}, {"month_no", Int64.Type}, {"month", type text},
                {"quarter", type text}, {"fiscal_period", type text}, {"is_actual", Int64.Type}})
in
    Typed

// ---------- query: dim_account ----------
let
    Source  = Csv.Document(File.Contents(DataFolder & "dim_account.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed   = Table.TransformColumnTypes(Headers, {
                {"account_id", type text}, {"account_name", type text}, {"account_group", type text},
                {"subgroup", type text}, {"sign", Int64.Type}, {"sort_order", Int64.Type}}),
    // Groups used as categories in the EBITDA bridge (waterfall) visual
    Bridge  = Table.AddColumn(Typed, "bridge_group", each
                if [account_group] = "Revenue" then "Revenue"
                else if [account_id] = "5000" then "Driver costs"
                else if [account_id] = "5100" then "Fuel"
                else if [account_id] = "5200" then "Vehicles"
                else if [account_id] = "5300" then "Subcontractors"
                else if [account_id] = "6000" then "Staff"
                else if [account_id] = "6300" then "Marketing"
                else "Other overheads", type text)
in
    Bridge

// ---------- query: dim_region ----------
let
    Source  = Csv.Document(File.Contents(DataFolder & "dim_region.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed   = Table.TransformColumnTypes(Headers, {{"region", type text}, {"region_type", type text}, {"sort_order", Int64.Type}})
in
    Typed

// ---------- query: fact_financials ----------
let
    Source  = Csv.Document(File.Contents(DataFolder & "fact_financials.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed   = Table.TransformColumnTypes(Headers, {
                {"date", type date}, {"region", type text}, {"account_id", type text},
                {"scenario", type text}, {"amount", Currency.Type}}),
    // Guard rail: stop the refresh if an unexpected scenario appears in the source
    Checked = if List.IsEmpty(List.Difference(List.Distinct(Typed[scenario]), {"Actual", "Budget", "Forecast", "Prior Year"}))
              then Typed else error "Unexpected scenario value in fact_financials"
in
    Checked

// ---------- query: fact_operations ----------
let
    Source  = Csv.Document(File.Contents(DataFolder & "fact_operations.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed   = Table.TransformColumnTypes(Headers, {
                {"date", type date}, {"region", type text}, {"scenario", type text},
                {"deliveries", Int64.Type}, {"on_time_pct", Percentage.Type}, {"drivers", Int64.Type}})
in
    Typed

// ---------- query: _Measures (empty table that holds the measures) ----------
let
    Source = #table({"x"}, {})
in
    Source
