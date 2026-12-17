import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, mean_squared_error


def forecast(monthly):
    empty = pd.DataFrame(), pd.DataFrame()
    if not {"Month","Revenue"}.issubset(monthly) or len(monthly)<12:
        return empty
    dates = pd.to_datetime(monthly.Month, errors="coerce")
    y = pd.to_numeric(monthly.Revenue, errors="coerce").to_numpy(dtype=float)
    cut = len(y) - 3
    if dates.isna().any() or not np.isfinite(y).all() or (y<0).any() or not y[:cut].any():
        return empty
    timeline = pd.date_range(dates.iloc[0], periods=len(y)+3, freq="MS")
    if not (timeline[:-3]==dates).all():
        return empty
    time = np.arange(len(timeline))/12
    x = np.column_stack([time,np.sin(2*np.pi*time),np.cos(2*np.pi*time)])
    model = Ridge(alpha=1).fit(x[:cut], y[:cut])
    pred = model.predict(x[cut:-3]).clip(0)
    baseline = np.repeat(y[cut-1],3)
    scores = pd.DataFrame([{"Method":name, "MAE":mean_absolute_error(y[cut:],p),
                            "RMSE":np.sqrt(mean_squared_error(y[cut:],p))}
                           for name,p in [("Ridge",pred),("Last month",baseline)]])
    future = model.fit(x[:-3],y).predict(x[-3:]).clip(0)
    result = pd.DataFrame({"Month":timeline.strftime("%Y-%m"),"Actual":np.r_[y,[np.nan]*3],
                           "Holdout":np.r_[[np.nan]*cut,pred,[np.nan]*3],
                           "Naive":np.r_[[np.nan]*cut,baseline,[np.nan]*3],
                           "Forecast":np.r_[[np.nan]*len(y),future]})
    return result, scores
