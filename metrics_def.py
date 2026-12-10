# Core metric definitions: each maps to one line in the ComCom consolidated ID dataset.
# Matching is on section prefix + category + sub_category + description (sch_ref is NOT stable across EDBs).
# None in sub_category means the field must be null.
METRICS = [
 # key, label, group, units, section_prefix, category, sub_category, description
 ("icps_avg","Average ICPs","Scale","No.","8(i): Billed Quantities by Price Component","Total","Consumer totals","Average no. of ICPs in disclosure year"),
 ("energy_gwh","Energy delivered to ICPs","Scale","GWh","9e(ii)","Electricity volumes carried",None,"Total energy delivered to ICPs"),
 ("max_demand_mw","Maximum coincident system demand","Scale","MW","9e(ii)","Maximum coincident system demand",None,"Maximum coincident system demand"),
 ("loss_ratio","Loss ratio","Network","proportion","9e(ii)","Electricity volumes carried",None,"Loss ratio"),
 ("circuit_km","Total circuit length (for supply)","Scale","km","9c","Total circuit length (for supply)","Total circuit length (km)","Total circuit length (for supply)"),
 ("overhead_km","Overhead circuit length","Scale","km","9c","Total circuit length (for supply)","Overhead (km)","Total circuit length (for supply)"),
 ("underground_km","Underground circuit length","Scale","km","9c","Total circuit length (for supply)","Underground (km)","Total circuit length (for supply)"),
 ("rab_open","Opening RAB","Financial","$000","4(i)","Total opening RAB value",None,"Total opening RAB value"),
 ("rab_close","Closing RAB","Financial","$000","4(i)","Total closing RAB value",None,"Total closing RAB value"),
 ("depreciation","Regulatory depreciation","Financial","$000","4(i)","Total depreciation",None,"Total depreciation"),
 ("revaluations","Revaluations","Financial","$000","4(i)","Total revaluations",None,"Total revaluations"),
 ("assets_commissioned","Assets commissioned","Financial","$000","4(i)","Assets commissioned",None,"Assets commissioned"),
 ("reg_income","Total regulatory income","Financial","$000","1(iv)","Total regulatory income",None,"Total regulatory income"),
 ("reg_profit","Regulatory profit (incl incentives/wash-ups)","Financial","$000","1(iv)","Regulatory profit/(loss) including financial incentives and wash-ups",None,"Regulatory profit/(loss) including financial incentives and wash-ups"),
 ("passthrough","Pass-through and recoverable costs","Financial","$000","1(iv)","Pass-through and recoverable costs excluding financial incentives and wash-ups",None,"Pass-through and recoverable costs excluding financial incentives and wash-ups"),
 ("line_rev","Total line charge revenue","Financial","$000","8(ii): Line Charge Revenues ($000) by Price Component","Total","Consumer totals","Total line charge revenue in disclosure year"),
 ("dist_line_rev","Distribution line charge revenue","Financial","$000","8(ii): Line Charge Revenues ($000) by Price Component","Total","Consumer totals","Total distribution line charge revenue"),
 ("roi_post_tax","ROI comparable to post-tax WACC","Financial","proportion","2(i)","ROI-comparable to a post tax WACC","Reflecting all revenue earned","Reflecting all revenue earned"),
 ("roi_vanilla","ROI comparable to vanilla WACC","Financial","proportion","2(i)","ROI-comparable to a vanilla WACC","Reflecting all revenue earned","Reflecting all revenue earned"),
 ("opex","Operational expenditure","Opex","$000","6b(i)","Operational expenditure",None,"Operational expenditure"),
 ("opex_network","Network opex","Opex","$000","6b(i)","Network opex",None,"Network opex"),
 ("opex_nonnetwork","Non-network opex","Opex","$000","6b(i)","Non-network opex",None,"Non-network opex"),
 ("opex_sie","Service interruptions and emergencies","Opex","$000","6b(i)","Network opex",None,"Total service interruptions and emergencies"),
 ("opex_veg","Vegetation management","Opex","$000","6b(i)","Network opex",None,"Total vegetation management"),
 ("opex_rcmi","Routine and corrective maintenance and inspection","Opex","$000","6b(i)","Network opex",None,"Routine and corrective maintenance and inspection"),
 ("opex_arr","Asset replacement and renewal (opex)","Opex","$000","6b(i)","Network opex",None,"Asset replacement and renewal"),
 ("opex_sons","System operations and network support","Opex","$000","6b(i)","Non-network opex",None,"System operations and network support"),
 ("opex_bs","Business support","Opex","$000","6b(i)","Non-network opex",None,"Business support"),
 ("capex_total","Expenditure on assets","Capex","$000","6a(i)","Expenditure on assets","Expenditure on assets","Expenditure on assets"),
 ("capex_network","Expenditure on network assets","Capex","$000","6a(i)","Network assets","Expenditure on network assets","Network assets"),
 ("capex_nonnetwork","Expenditure on non-network assets","Capex","$000","6a(i)","Non-network assets","Expenditure on non-network assets","Expenditure on non-network assets"),
 ("capex_cc","Consumer connection","Capex","$000","6a(i)","Network assets","Consumer connection","Consumer connection"),
 ("capex_growth","System growth","Capex","$000","6a(i)","Network assets","System growth","System growth"),
 ("capex_arr","Asset replacement and renewal (capex)","Capex","$000","6a(i)","Network assets","Asset replacement and renewal","Asset replacement and renewal"),
 ("capex_reloc","Asset relocations","Capex","$000","6a(i)","Network assets","Asset relocations","Asset relocations"),
 ("capex_rse","Reliability, safety and environment","Capex","$000","6a(i)","Network assets","Reliability, safety and environment","Total reliability, safety and environment"),
 ("cap_contrib","Capital contributions","Capex","$000","6a(i)","Capital expenditure","Value of capital contributions","Value of capital contributions"),
 ("saidi_b","SAIDI Class B (planned)","Reliability","minutes","10(i)","SAIFI and SAIDI by class","SAIDI","Class B (planned interruptions on the network)"),
 ("saidi_c","SAIDI Class C (unplanned)","Reliability","minutes","10(i)","SAIFI and SAIDI by class","SAIDI","Class C (unplanned interruptions on the network)"),
 ("saifi_b","SAIFI Class B (planned)","Reliability","interruptions","10(i)","SAIFI and SAIDI by class","SAIFI","Class B (planned interruptions on the network)"),
 ("saifi_c","SAIFI Class C (unplanned)","Reliability","interruptions","10(i)","SAIFI and SAIDI by class","SAIFI","Class C (unplanned interruptions on the network)"),
 ("saidi_bc_norm","Normalised SAIDI Classes B & C","Reliability","minutes","10(i)","Normalised SAIFI and SAIDI","SAIDI","Classes B & C (interruptions on the network)"),
 ("saifi_bc_norm","Normalised SAIFI Classes B & C","Reliability","interruptions","10(i)","Normalised SAIFI and SAIDI","SAIFI","Classes B & C (interruptions on the network)"),
 ("saidi_c_prev","SAIDI Class C (previous method)","Reliability","minutes","10(i)","Transitional SAIFI and SAIDI (previous method)","SAIDI","Class C (unplanned interruptions on the network)"),
 ("saifi_c_prev","SAIFI Class C (previous method)","Reliability","interruptions","10(i)","Transitional SAIFI and SAIDI (previous method)","SAIFI","Class C (unplanned interruptions on the network)"),
 ("int_per_100km","Interruptions per 100 circuit km","Reliability","No.","1(v)","Interruptions per 100 circuit km",None,"Interruptions per 100 circuit km"),
]

# Derived metrics: key, label, group, units, expression (pandas eval on wide frame)
DERIVED = [
 ("icp_density","ICPs per km","Density","ICP/km","icps_avg / circuit_km"),
 ("energy_per_icp","Energy per ICP","Density","MWh/ICP","energy_gwh * 1000 / icps_avg"),
 ("ug_share","Underground share of circuit","Network","proportion","underground_km / circuit_km"),
 ("opex_per_icp","Opex per ICP","Efficiency","$/ICP","opex * 1000 / icps_avg"),
 ("opex_per_km","Opex per km","Efficiency","$/km","opex * 1000 / circuit_km"),
 ("netopex_per_km","Network opex per km","Efficiency","$/km","opex_network * 1000 / circuit_km"),
 ("nonnetopex_per_icp","Non-network opex per ICP","Efficiency","$/ICP","opex_nonnetwork * 1000 / icps_avg"),
 ("veg_per_ohkm","Vegetation mgmt per overhead km","Efficiency","$/km","opex_veg * 1000 / overhead_km"),
 ("opex_to_rab","Opex / opening RAB","Efficiency","proportion","opex / rab_open"),
 ("capex_per_icp","Capex per ICP","Investment","$/ICP","capex_total * 1000 / icps_avg"),
 ("capex_per_km","Capex per km","Investment","$/km","capex_total * 1000 / circuit_km"),
 ("arr_to_dep","Renewal capex / depreciation","Investment","ratio","capex_arr / depreciation"),
 ("capex_to_dep","Total capex / depreciation","Investment","ratio","capex_total / depreciation"),
 ("rab_per_icp","Closing RAB per ICP","Financial","$/ICP","rab_close * 1000 / icps_avg"),
 ("rab_per_km","Closing RAB per km","Financial","$/km","rab_close * 1000 / circuit_km"),
 ("rab_growth","RAB growth (closing/opening - 1)","Financial","proportion","rab_close / rab_open - 1"),
 ("rev_per_icp","Line charge revenue per ICP","Pricing","$/ICP","line_rev * 1000 / icps_avg"),
 ("rev_per_mwh","Line charge revenue per MWh","Pricing","$/MWh","line_rev / energy_gwh"),
 ("dist_rev_per_icp","Distribution revenue per ICP","Pricing","$/ICP","dist_line_rev * 1000 / icps_avg"),
 ("saidi_bc","SAIDI Classes B + C (raw)","Reliability","minutes","saidi_b + saidi_c"),
]

# Combined series for amalgamated EDBs: (combined name, member EDBs, successor EDB that reports
# the merged business from the first post-merger year). Pre-merger years are aggregated from members.
COMBINED = [
 ("Network Tasman (incl. Nelson)", ["Network Tasman", "Nelson Electricity"], "Network Tasman"),  # amalgamated 31 March 2026
]
# How each disclosed metric combines across members. "sum"; ("wavg", weight_metric) for a weighted average;
# None = not combinable (left blank). Derived metrics are recalculated from the combined base metrics.
_SUM = ["icps_avg","energy_gwh","circuit_km","overhead_km","underground_km","rab_open","rab_close","depreciation",
        "revaluations","assets_commissioned","reg_income","reg_profit","passthrough","line_rev","dist_line_rev",
        "opex","opex_network","opex_nonnetwork","opex_sie","opex_veg","opex_rcmi","opex_arr","opex_sons","opex_bs",
        "capex_total","capex_network","capex_nonnetwork","capex_cc","capex_growth","capex_arr","capex_reloc","capex_rse","cap_contrib"]
COMBINE_RULE = {k: "sum" for k in _SUM}
COMBINE_RULE.update({
 "max_demand_mw": None,                       # coincident peak of the merged network is not the sum of the two
 "loss_ratio": ("wavg", "energy_gwh"),        # approximation
 "roi_post_tax": ("wavg", "rab_open"),        # approximation
 "roi_vanilla": ("wavg", "rab_open"),         # approximation
 "int_per_100km": ("wavg", "circuit_km"),
 **{k: ("wavg", "icps_avg") for k in ["saidi_b","saidi_c","saifi_b","saifi_c","saidi_bc_norm","saifi_bc_norm","saidi_c_prev","saifi_c_prev"]},
})
