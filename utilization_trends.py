"""Weighted utilization and exponentially-smoothed saturation timeline."""

def analyze(data):
    total_cpu,total_wall,average=0.0,0.0,None
    rows=[]
    for interval in data["intervals"]:
        cpu,wall=interval["cpu_delta"],interval["wall_delta"]
        if wall<=0 or cpu<0: raise ValueError("Invalid interval")
        total_cpu+=cpu; total_wall+=wall
        current=100*cpu/wall
        average=current if average is None else .4*current+.6*average
        rows.append({"id":interval["id"],"utilization":round(current,3),"ema":round(average,3),
                     "saturated":current>=data["threshold"]})
    return {"series":rows,"weighted_utilization":round(100*total_cpu/total_wall,3) if total_wall else 0,
            "saturated_intervals":sum(r["saturated"] for r in rows)}
