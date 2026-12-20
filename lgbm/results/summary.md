# LightGBM results

Test period 2026-11-15 .. 11-29 (2.4 M station x time rows per horizon). Bike MAE / RMSE in bikes; PR-AUC for empty (0 bikes) and full (0 docks) at t + h.


## 1. Main results (baselines vs LightGBM)

|   h | model       |   mae_bikes |   rmse_bikes |   empty_pr_auc |   empty_f1 |   full_pr_auc |   full_f1 |
|----:|:------------|------------:|-------------:|---------------:|-----------:|--------------:|----------:|
|  15 | persistence |      1.2655 |       2.3887 |         0.4614 |     0.5878 |        0.4257 |    0.5467 |
|  15 | hist_avg    |      4.2611 |       6.0197 |         0.2355 |     0.3193 |        0.1545 |    0.245  |
|  15 | linear      |      1.3705 |       2.3053 |         0.5437 |     0.5677 |        0.4695 |    0.5212 |
|  15 | M0          |      1.24   |       2.2806 |         0.6034 |     0.598  |        0.5549 |    0.5552 |
|  15 | M1          |      1.2315 |       2.2633 |         0.6191 |     0.5992 |        0.5756 |    0.5584 |
|  15 | M2          |      1.2238 |       2.2456 |         0.6278 |     0.6013 |        0.5811 |    0.5587 |
|  15 | M3          |      1.2255 |       2.2495 |         0.6268 |     0.6022 |        0.5814 |    0.5557 |
|  15 | M4          |      1.2239 |       2.2436 |         0.6283 |     0.6032 |        0.5858 |    0.5618 |
|  15 | M5          |      1.1984 |       2.1932 |         0.6395 |     0.6092 |        0.5968 |    0.5682 |
|  15 | FINAL       |      1.1887 |       2.1727 |         0.646  |     0.6124 |        0.6061 |    0.5744 |
|  30 | persistence |      1.9219 |       3.4306 |         0.3424 |     0.4677 |        0.2928 |    0.4169 |
|  30 | hist_avg    |      4.2632 |       6.0219 |         0.2353 |     0.3189 |        0.1545 |    0.2449 |
|  30 | linear      |      2.0079 |       3.2003 |         0.4232 |     0.47   |        0.337  |    0.4133 |
|  30 | M0          |      1.8204 |       3.1342 |         0.4699 |     0.4967 |        0.4054 |    0.4391 |
|  30 | M1          |      1.7951 |       3.0924 |         0.4891 |     0.4992 |        0.43   |    0.4437 |
|  30 | M2          |      1.7711 |       3.0443 |         0.502  |     0.505  |        0.4395 |    0.4484 |
|  30 | M3          |      1.7765 |       3.0509 |         0.5006 |     0.5035 |        0.4381 |    0.4479 |
|  30 | M4          |      1.7674 |       3.0338 |         0.5029 |     0.5046 |        0.4423 |    0.4537 |
|  30 | M5          |      1.7137 |       2.9389 |         0.5182 |     0.5157 |        0.4586 |    0.4638 |
|  30 | FINAL       |      1.6934 |       2.899  |         0.526  |     0.5196 |        0.4738 |    0.4736 |
|  60 | persistence |      2.8392 |       4.8275 |         0.2396 |     0.3511 |        0.1777 |    0.2892 |
|  60 | hist_avg    |      4.2652 |       6.0237 |         0.2353 |     0.3186 |        0.1544 |    0.2451 |
|  60 | linear      |      2.8043 |       4.2351 |         0.3156 |     0.3802 |        0.2239 |    0.3101 |
|  60 | M0          |      2.5326 |       4.1007 |         0.3497 |     0.4    |        0.269  |    0.3295 |
|  60 | M1          |      2.4784 |       4.0212 |         0.3716 |     0.4076 |        0.2865 |    0.334  |
|  60 | M2          |      2.4164 |       3.908  |         0.3922 |     0.4178 |        0.3071 |    0.3472 |
|  60 | M3          |      2.4229 |       3.9118 |         0.3905 |     0.4158 |        0.3054 |    0.3437 |
|  60 | M4          |      2.4176 |       3.9052 |         0.3953 |     0.4192 |        0.3085 |    0.3488 |
|  60 | M5          |      2.3057 |       3.7137 |         0.4112 |     0.4325 |        0.3349 |    0.3722 |
|  60 | FINAL       |      2.277  |       3.6617 |         0.4234 |     0.4402 |        0.3522 |    0.3826 |


## 2. FINAL vs persistence

Negative MAE / RMSE change = fewer bikes of error. PR-AUC gain in absolute points.

|   h | model   |   mae_change_pct |   rmse_change_pct |   empty_pr_auc_gain |   full_pr_auc_gain |
|----:|:--------|-----------------:|------------------:|--------------------:|-------------------:|
|  15 | FINAL   |           -6.066 |            -9.042 |               0.185 |              0.18  |
|  30 | FINAL   |          -11.887 |           -15.494 |               0.184 |              0.181 |
|  60 | FINAL   |          -19.803 |           -24.15  |               0.184 |              0.175 |


## 3. Feature ablation: adding one layer at a time

Each row compares a variant with the one before it (same LightGBM settings, split and metrics). Gains depend on the order layers are added.

|   h | step     | added           |   mae_change |   rmse_change |   empty_pr_auc_gain |   full_pr_auc_gain |
|----:|:---------|:----------------|-------------:|--------------:|--------------------:|-------------------:|
|  15 | M1 vs M0 | Calendar        |      -0.0085 |       -0.0174 |              0.0156 |             0.0206 |
|  15 | M2 vs M1 | Geo & MRT       |      -0.0078 |       -0.0176 |              0.0088 |             0.0055 |
|  15 | M3 vs M2 | Weather         |       0.0017 |        0.0038 |             -0.001  |             0.0003 |
|  15 | M4 vs M3 | Neighbors       |      -0.0015 |       -0.0059 |              0.0014 |             0.0044 |
|  15 | M5 vs M4 | Station profile |      -0.0255 |       -0.0503 |              0.0112 |             0.011  |
|  30 | M1 vs M0 | Calendar        |      -0.0253 |       -0.0418 |              0.0193 |             0.0246 |
|  30 | M2 vs M1 | Geo & MRT       |      -0.0241 |       -0.0481 |              0.0129 |             0.0095 |
|  30 | M3 vs M2 | Weather         |       0.0054 |        0.0066 |             -0.0014 |            -0.0014 |
|  30 | M4 vs M3 | Neighbors       |      -0.009  |       -0.0171 |              0.0023 |             0.0041 |
|  30 | M5 vs M4 | Station profile |      -0.0537 |       -0.0949 |              0.0153 |             0.0163 |
|  60 | M1 vs M0 | Calendar        |      -0.0542 |       -0.0795 |              0.0219 |             0.0175 |
|  60 | M2 vs M1 | Geo & MRT       |      -0.0621 |       -0.1132 |              0.0206 |             0.0206 |
|  60 | M3 vs M2 | Weather         |       0.0065 |        0.0038 |             -0.0017 |            -0.0016 |
|  60 | M4 vs M3 | Neighbors       |      -0.0053 |       -0.0066 |              0.0047 |             0.0031 |
|  60 | M5 vs M4 | Station profile |      -0.1119 |       -0.1914 |              0.0159 |             0.0264 |


## 4. Leave-one-out: removing one layer from the full model M4

Positive = the full model is better, i.e. the removed layer carried information no other layer replaced. M4 without E is M3.

|   h | removed   | variant   |   mae_increase |   rmse_increase |   empty_pr_auc_loss |   full_pr_auc_loss |
|----:|:----------|:----------|---------------:|----------------:|--------------------:|-------------------:|
|  15 | Calendar  | M4-B      |         0.0138 |          0.0259 |              0.0148 |             0.0218 |
|  15 | Geo & MRT | M4-C      |         0.0043 |          0.0131 |              0.0065 |             0.0034 |
|  15 | Weather   | M4-D      |        -0.0022 |         -0.002  |             -0.0012 |             0.0016 |
|  15 | Neighbors | M3        |         0.0015 |          0.0059 |              0.0014 |             0.0044 |
|  30 | Calendar  | M4-B      |         0.0458 |          0.0773 |              0.0194 |             0.0273 |
|  30 | Geo & MRT | M4-C      |         0.0173 |          0.0379 |              0.0098 |             0.005  |
|  30 | Weather   | M4-D      |        -0.0038 |         -0.0069 |             -0.0008 |             0.0035 |
|  30 | Neighbors | M3        |         0.009  |          0.0171 |              0.0023 |             0.0041 |
|  60 | Calendar  | M4-B      |         0.103  |          0.1519 |              0.0303 |             0.0304 |
|  60 | Geo & MRT | M4-C      |         0.0424 |          0.0775 |              0.0159 |             0.0138 |
|  60 | Weather   | M4-D      |        -0.0115 |         -0.0142 |              0.0001 |            -0.0001 |
|  60 | Neighbors | M3        |         0.0053 |          0.0066 |              0.0047 |             0.0031 |


## 5. Feature importance (share of total gain) by layer

| model   |   h | task   |   Calendar |   Geo & MRT |   History |   Neighbors |   Station profile |   Weather |
|:--------|----:|:-------|-----------:|------------:|----------:|------------:|------------------:|----------:|
| FINAL   |  15 | empty  |      0.016 |       0.009 |     0.904 |       0.029 |             0.035 |     0.007 |
| FINAL   |  15 | full   |      0.016 |       0.006 |     0.92  |       0.03  |             0.022 |     0.007 |
| FINAL   |  15 | reg    |      0.098 |       0.184 |     0.246 |       0.051 |             0.324 |     0.096 |
| FINAL   |  30 | empty  |      0.023 |       0.013 |     0.826 |       0.062 |             0.063 |     0.013 |
| FINAL   |  30 | full   |      0.022 |       0.007 |     0.873 |       0.042 |             0.043 |     0.012 |
| FINAL   |  30 | reg    |      0.097 |       0.146 |     0.28  |       0.053 |             0.314 |     0.111 |
| FINAL   |  60 | empty  |      0.032 |       0.02  |     0.621 |       0.181 |             0.122 |     0.024 |
| FINAL   |  60 | full   |      0.028 |       0.011 |     0.589 |       0.268 |             0.084 |     0.021 |
| FINAL   |  60 | reg    |      0.09  |       0.141 |     0.284 |       0.04  |             0.336 |     0.109 |
| M4      |  15 | empty  |      0.017 |       0.016 |     0.919 |       0.036 |           nan     |     0.012 |
| M4      |  15 | full   |      0.014 |       0.01  |     0.936 |       0.028 |           nan     |     0.011 |
| M4      |  15 | reg    |      0.124 |       0.242 |     0.378 |       0.086 |           nan     |     0.17  |
| M4      |  30 | empty  |      0.027 |       0.025 |     0.854 |       0.074 |           nan     |     0.02  |
| M4      |  30 | full   |      0.02  |       0.015 |     0.908 |       0.041 |           nan     |     0.017 |
| M4      |  30 | reg    |      0.113 |       0.242 |     0.402 |       0.09  |           nan     |     0.154 |
| M4      |  60 | empty  |      0.043 |       0.041 |     0.625 |       0.258 |           nan     |     0.033 |
| M4      |  60 | full   |      0.03  |       0.027 |     0.482 |       0.431 |           nan     |     0.031 |
| M4      |  60 | reg    |      0.131 |       0.224 |     0.439 |       0.076 |           nan     |     0.13  |
| M5      |  15 | empty  |      0.016 |       0.01  |     0.894 |       0.035 |             0.036 |     0.009 |
| M5      |  15 | full   |      0.015 |       0.005 |     0.934 |       0.018 |             0.02  |     0.007 |
| M5      |  15 | reg    |      0.087 |       0.151 |     0.285 |       0.069 |             0.278 |     0.129 |
| M5      |  30 | empty  |      0.02  |       0.011 |     0.829 |       0.067 |             0.06  |     0.012 |
| M5      |  30 | full   |      0.021 |       0.008 |     0.89  |       0.026 |             0.042 |     0.014 |
| M5      |  30 | reg    |      0.083 |       0.136 |     0.298 |       0.066 |             0.306 |     0.111 |
| M5      |  60 | empty  |      0.032 |       0.023 |     0.55  |       0.249 |             0.12  |     0.026 |
| M5      |  60 | full   |      0.03  |       0.012 |     0.432 |       0.429 |             0.078 |     0.02  |
| M5      |  60 | reg    |      0.076 |       0.141 |     0.305 |       0.057 |             0.305 |     0.117 |


## 5b. Top 10 features at h = 60

| model   |   h | task   |   rank | feature               | layer           |   gain_share |
|:--------|----:|:-------|-------:|:----------------------|:----------------|-------------:|
| FINAL   |  60 | reg    |      1 | prof_d_ratio          | Station profile |        0.114 |
| FINAL   |  60 | reg    |      2 | prof_n_tgt            | Station profile |        0.053 |
| FINAL   |  60 | reg    |      3 | ratio_t               | History         |        0.047 |
| FINAL   |  60 | reg    |      4 | bikes_t               | History         |        0.043 |
| FINAL   |  60 | reg    |      5 | prof_empty_tgt        | Station profile |        0.036 |
| FINAL   |  60 | reg    |      6 | prof_ratio_tgt        | Station profile |        0.035 |
| FINAL   |  60 | reg    |      7 | ratio_7d_tgt_h60      | History         |        0.03  |
| FINAL   |  60 | reg    |      8 | minute_of_day         | Calendar        |        0.028 |
| FINAL   |  60 | reg    |      9 | docks_t               | History         |        0.026 |
| FINAL   |  60 | reg    |     10 | ratio_1d_tgt_h60      | History         |        0.023 |
| FINAL   |  60 | empty  |      1 | bikes_t               | History         |        0.287 |
| FINAL   |  60 | empty  |      2 | ratio_t               | History         |        0.161 |
| FINAL   |  60 | empty  |      3 | nbr_ratio_mean        | Neighbors       |        0.147 |
| FINAL   |  60 | empty  |      4 | roll60_min            | History         |        0.09  |
| FINAL   |  60 | empty  |      5 | prof_empty_tgt        | Station profile |        0.072 |
| FINAL   |  60 | empty  |      6 | docks_t               | History         |        0.033 |
| FINAL   |  60 | empty  |      7 | nbr_full_frac         | Neighbors       |        0.024 |
| FINAL   |  60 | empty  |      8 | prof_d_ratio          | Station profile |        0.019 |
| FINAL   |  60 | empty  |      9 | zero_bikes_60m        | History         |        0.018 |
| FINAL   |  60 | empty  |     10 | tod_cos               | Calendar        |        0.011 |
| FINAL   |  60 | full   |      1 | docks_t               | History         |        0.405 |
| FINAL   |  60 | full   |      2 | nbr_full_frac         | Neighbors       |        0.221 |
| FINAL   |  60 | full   |      3 | zero_docks_60m        | History         |        0.12  |
| FINAL   |  60 | full   |      4 | prof_full_tgt         | Station profile |        0.057 |
| FINAL   |  60 | full   |      5 | nbr_ratio_mean        | Neighbors       |        0.037 |
| FINAL   |  60 | full   |      6 | ratio_t               | History         |        0.032 |
| FINAL   |  60 | full   |      7 | fc_wind_speed_10m_h60 | Weather         |        0.012 |
| FINAL   |  60 | full   |      8 | tod_cos               | Calendar        |        0.011 |
| FINAL   |  60 | full   |      9 | prof_d_ratio          | Station profile |        0.01  |
| FINAL   |  60 | full   |     10 | minute_of_day         | Calendar        |        0.008 |
| M5      |  60 | reg    |      1 | prof_d_ratio          | Station profile |        0.093 |
| M5      |  60 | reg    |      2 | prof_n_tgt            | Station profile |        0.044 |
| M5      |  60 | reg    |      3 | ratio_t               | History         |        0.04  |
| M5      |  60 | reg    |      4 | bikes_t               | History         |        0.033 |
| M5      |  60 | reg    |      5 | prof_ratio_tgt        | Station profile |        0.033 |
| M5      |  60 | reg    |      6 | prof_empty_tgt        | Station profile |        0.032 |
| M5      |  60 | reg    |      7 | ratio_7d_tgt_h60      | History         |        0.031 |
| M5      |  60 | reg    |      8 | ratio_1d_tgt_h60      | History         |        0.026 |
| M5      |  60 | reg    |      9 | nbr_ratio_mean        | Neighbors       |        0.025 |
| M5      |  60 | reg    |     10 | ratio_7d              | History         |        0.024 |
| M5      |  60 | empty  |      1 | bikes_t               | History         |        0.218 |
| M5      |  60 | empty  |      2 | nbr_ratio_mean        | Neighbors       |        0.214 |
| M5      |  60 | empty  |      3 | ratio_t               | History         |        0.149 |
| M5      |  60 | empty  |      4 | roll60_min            | History         |        0.09  |
| M5      |  60 | empty  |      5 | prof_empty_tgt        | Station profile |        0.065 |
| M5      |  60 | empty  |      6 | docks_t               | History         |        0.033 |
| M5      |  60 | empty  |      7 | nbr_full_frac         | Neighbors       |        0.027 |
| M5      |  60 | empty  |      8 | prof_d_ratio          | Station profile |        0.019 |
| M5      |  60 | empty  |      9 | zero_bikes_60m        | History         |        0.017 |
| M5      |  60 | empty  |     10 | fc_wind_speed_10m_h60 | Weather         |        0.011 |
| M5      |  60 | full   |      1 | nbr_full_frac         | Neighbors       |        0.389 |
| M5      |  60 | full   |      2 | docks_t               | History         |        0.278 |
| M5      |  60 | full   |      3 | zero_docks_60m        | History         |        0.096 |
| M5      |  60 | full   |      4 | prof_full_tgt         | Station profile |        0.049 |
| M5      |  60 | full   |      5 | nbr_ratio_mean        | Neighbors       |        0.032 |
| M5      |  60 | full   |      6 | ratio_t               | History         |        0.019 |
| M5      |  60 | full   |      7 | minute_of_day         | Calendar        |        0.016 |
| M5      |  60 | full   |      8 | fc_wind_speed_10m_h60 | Weather         |        0.011 |
| M5      |  60 | full   |      9 | prof_d_ratio          | Station profile |        0.009 |
| M5      |  60 | full   |     10 | bikes_t               | History         |        0.007 |
| M4      |  60 | reg    |      1 | ratio_7d_tgt_h60      | History         |        0.061 |
| M4      |  60 | reg    |      2 | ratio_1d_tgt_h60      | History         |        0.055 |
| M4      |  60 | reg    |      3 | ratio_7d              | History         |        0.042 |
| M4      |  60 | reg    |      4 | bikes_t               | History         |        0.04  |
| M4      |  60 | reg    |      5 | tod_sin               | Calendar        |        0.039 |
| M4      |  60 | reg    |      6 | ratio_1d              | History         |        0.037 |
| M4      |  60 | reg    |      7 | ratio_t               | History         |        0.035 |
| M4      |  60 | reg    |      8 | tod_cos               | Calendar        |        0.034 |
| M4      |  60 | reg    |      9 | geo_mrt_distance_m    | Geo & MRT       |        0.033 |
| M4      |  60 | reg    |     10 | minute_of_day         | Calendar        |        0.032 |
| M4      |  60 | empty  |      1 | bikes_t               | History         |        0.297 |
| M4      |  60 | empty  |      2 | nbr_ratio_mean        | Neighbors       |        0.225 |
| M4      |  60 | empty  |      3 | roll60_min            | History         |        0.106 |
| M4      |  60 | empty  |      4 | ratio_t               | History         |        0.094 |
| M4      |  60 | empty  |      5 | docks_t               | History         |        0.038 |
| M4      |  60 | empty  |      6 | ratio_1d_tgt_h60      | History         |        0.022 |
| M4      |  60 | empty  |      7 | ratio_7d_tgt_h60      | History         |        0.016 |
| M4      |  60 | empty  |      8 | nbr_full_frac         | Neighbors       |        0.016 |
| M4      |  60 | empty  |      9 | roll60_std            | History         |        0.013 |
| M4      |  60 | empty  |     10 | fc_wind_speed_10m_h60 | Weather         |        0.013 |
| M4      |  60 | full   |      1 | nbr_full_frac         | Neighbors       |        0.394 |
| M4      |  60 | full   |      2 | docks_t               | History         |        0.356 |
| M4      |  60 | full   |      3 | nbr_ratio_mean        | Neighbors       |        0.029 |
| M4      |  60 | full   |      4 | zero_docks_60m        | History         |        0.028 |
| M4      |  60 | full   |      5 | ratio_t               | History         |        0.018 |
| M4      |  60 | full   |      6 | fc_wind_speed_10m_h60 | Weather         |        0.014 |
| M4      |  60 | full   |      7 | ratio_7d_tgt_h60      | History         |        0.014 |
| M4      |  60 | full   |      8 | ratio_1d_tgt_h60      | History         |        0.012 |
| M4      |  60 | full   |      9 | roll60_std            | History         |        0.012 |
| M4      |  60 | full   |     10 | minute_of_day         | Calendar        |        0.01  |


## 6. Scenario breakdown at h = 60

mae_* = bike MAE, emptyAP_* = PR-AUC for empty, emptyROC_* = ROC-AUC for empty. PR-AUC rises with the share of empty rows, so compare scenarios with ROC-AUC and MAE. The test period has 3 days with rain (11-15, 11-24, 11-26), so the raining rows are few.

|   h | scenario                        |    rows |   empty_rate |   mae_persistence |   emptyAP_persistence |   emptyROC_persistence |   mae_hist_avg |   emptyAP_hist_avg |   mae_M0 |   emptyAP_M0 |   emptyROC_M0 |   mae_M1 |   emptyAP_M1 |   mae_M2 |   emptyAP_M2 |   mae_M3 |   emptyAP_M3 |   mae_M4 |   emptyAP_M4 |   emptyROC_M4 |   mae_M5 |   emptyAP_M5 |   emptyROC_M5 |   mae_FINAL |   emptyAP_FINAL |   emptyROC_FINAL |
|----:|:--------------------------------|--------:|-------------:|------------------:|----------------------:|-----------------------:|---------------:|-------------------:|---------:|-------------:|--------------:|---------:|-------------:|---------:|-------------:|---------:|-------------:|---------:|-------------:|--------------:|---------:|-------------:|--------------:|------------:|----------------:|-----------------:|
|  60 | MRT within 500 m                | 1383226 |       0.0601 |            3.0466 |                0.2465 |                 0.8464 |         4.3833 |             0.247  |   2.713  |       0.3571 |        0.8884 |   2.659  |       0.3789 |   2.5905 |       0.4005 |   2.5963 |       0.3979 |   2.5905 |       0.4027 |        0.8994 |   2.4658 |       0.418  |        0.9073 |      2.4367 |          0.4301 |           0.9106 |
|  60 | No MRT within 500 m             |  985680 |       0.0434 |            2.5482 |                0.227  |                 0.8638 |         4.0995 |             0.2124 |   2.2795 |       0.3354 |        0.9084 |   2.2251 |       0.3581 |   2.1719 |       0.3756 |   2.1796 |       0.3757 |   2.1749 |       0.3805 |        0.9194 |   2.081  |       0.3978 |        0.9258 |      2.0528 |          0.4096 |           0.9292 |
|  60 | Rush hour (workday 7-10, 17-20) |  375235 |       0.0764 |            4.367  |                0.2165 |                 0.7895 |         4.3458 |             0.2614 |   3.5683 |       0.2988 |        0.844  |   3.4926 |       0.3076 |   3.3672 |       0.3301 |   3.3618 |       0.324  |   3.3599 |       0.3298 |        0.8595 |   3.113  |       0.3553 |        0.8747 |      3.0501 |          0.3679 |           0.8796 |
|  60 | Off-peak                        | 1993671 |       0.0488 |            2.5517 |                0.249  |                 0.8712 |         4.25   |             0.2262 |   2.3377 |       0.3629 |        0.907  |   2.2876 |       0.3866 |   2.2374 |       0.4074 |   2.2462 |       0.4066 |   2.2403 |       0.411  |        0.9166 |   2.1537 |       0.4246 |        0.9224 |      2.1315 |          0.4366 |           0.9254 |
|  60 | Raining (rain in last hour)     |  117084 |       0.0185 |            1.9898 |                0.1524 |                 0.8751 |         4.686  |             0.0823 |   1.9108 |       0.2585 |        0.9252 |   2.0005 |       0.2483 |   2.0104 |       0.2512 |   1.843  |       0.2803 |   1.8416 |       0.2806 |        0.9366 |   1.7643 |       0.2968 |        0.9404 |      1.7652 |          0.3104 |           0.9447 |
|  60 | Dry                             | 2251822 |       0.055  |            2.8834 |                0.2416 |                 0.8522 |         4.2433 |             0.24   |   2.565  |       0.3513 |        0.8949 |   2.5033 |       0.3737 |   2.4375 |       0.3946 |   2.453  |       0.3924 |   2.4476 |       0.3972 |        0.9059 |   2.3338 |       0.4131 |        0.9134 |      2.3036 |          0.4253 |           0.9167 |
|  60 | Workday                         | 1510074 |       0.0606 |            2.9329 |                0.2498 |                 0.8441 |         4.1013 |             0.2735 |   2.5453 |       0.3636 |        0.8934 |   2.4841 |       0.3847 |   2.4158 |       0.4067 |   2.4127 |       0.4063 |   2.4113 |       0.4099 |        0.9056 |   2.2763 |       0.4293 |        0.9142 |      2.2398 |          0.4407 |           0.9177 |
|  60 | Weekend / holiday               |  858832 |       0.0402 |            2.6745 |                0.2151 |                 0.8735 |         4.5534 |             0.1405 |   2.5103 |       0.3118 |        0.9006 |   2.4686 |       0.3342 |   2.4173 |       0.3513 |   2.4409 |       0.348  |   2.4286 |       0.3549 |        0.9085 |   2.3574 |       0.3621 |        0.9131 |      2.3424 |          0.3739 |           0.916  |


## 7. Where each layer pays off (h = 60): PR-AUC gain for empty when the layer is added

| scenario                        |   Calendar |   Geo & MRT |   Neighbors |   Station profile |   Weather |
|:--------------------------------|-----------:|------------:|------------:|------------------:|----------:|
| Dry                             |     0.0224 |      0.0209 |      0.0048 |            0.0159 |   -0.0022 |
| MRT within 500 m                |     0.0218 |      0.0216 |      0.0048 |            0.0154 |   -0.0026 |
| No MRT within 500 m             |     0.0227 |      0.0175 |      0.0048 |            0.0173 |    0      |
| Off-peak                        |     0.0237 |      0.0208 |      0.0044 |            0.0136 |   -0.0008 |
| Raining (rain in last hour)     |    -0.0103 |      0.003  |      0.0003 |            0.0163 |    0.029  |
| Rush hour (workday 7-10, 17-20) |     0.0088 |      0.0225 |      0.0058 |            0.0255 |   -0.0061 |
| Weekend / holiday               |     0.0224 |      0.0171 |      0.007  |            0.0072 |   -0.0034 |
| Workday                         |     0.0211 |      0.0219 |      0.0035 |            0.0194 |   -0.0003 |


## 8. Rebalancing evaluation: setup

Decision every 30 min, 06:00-23:30, test period. Scores: P(empty / full at t + 60) from each model; persistence ranks by the current number of bikes (docks). Truth: minutes empty (full) during (t+15, t+60]. proactive = only stations not yet empty (full) at t.

| task   | proactive   |   decisions |   stations_per_decision |   events |   stockout_minutes |
|:-------|:------------|------------:|------------------------:|---------:|-------------------:|
| empty  | False       |         489 |                  1804.2 |   123362 |        2.34266e+06 |
| empty  | True        |         489 |                  1704   |    87770 |        1.49715e+06 |
| full   | False       |         489 |                  1804.2 |    51198 |   869855           |
| full   | True        |         489 |                  1765.4 |    39089 |   614090           |


## 8a. Rebalancing, empty stations, proactive (not yet empty at t)

| policy      |   minutes_covered@20 |   minutes_covered@50 |   minutes_covered@100 |   precision@20 |   precision@50 |   precision@100 |   share_of_oracle@20 |   share_of_oracle@50 |   share_of_oracle@100 |
|:------------|---------------------:|---------------------:|----------------------:|---------------:|---------------:|----------------:|---------------------:|---------------------:|----------------------:|
| FINAL       |                0.109 |                0.226 |                 0.375 |          0.695 |          0.621 |           0.544 |                0.441 |                0.453 |                 0.493 |
| M0          |                0.092 |                0.2   |                 0.342 |          0.648 |          0.585 |           0.518 |                0.374 |                0.401 |                 0.45  |
| M4          |                0.1   |                0.213 |                 0.357 |          0.666 |          0.602 |           0.528 |                0.408 |                0.427 |                 0.469 |
| M5          |                0.106 |                0.221 |                 0.368 |          0.687 |          0.613 |           0.537 |                0.431 |                0.443 |                 0.484 |
| hist_avg    |                0.063 |                0.137 |                 0.24  |          0.413 |          0.381 |           0.349 |                0.254 |                0.276 |                 0.315 |
| oracle      |                0.246 |                0.498 |                 0.76  |          0.998 |          0.983 |           0.956 |                1     |                1     |                 1     |
| persistence |                0.052 |                0.135 |                 0.265 |          0.418 |          0.421 |           0.41  |                0.213 |                0.271 |                 0.348 |


## 8a. Rebalancing, empty stations, all stations

| policy      |   minutes_covered@20 |   minutes_covered@50 |   minutes_covered@100 |   precision@20 |   precision@50 |   precision@100 |   share_of_oracle@20 |   share_of_oracle@50 |   share_of_oracle@100 |
|:------------|---------------------:|---------------------:|----------------------:|---------------:|---------------:|----------------:|---------------------:|---------------------:|----------------------:|
| FINAL       |                0.094 |                0.204 |                 0.351 |          0.811 |          0.755 |           0.69  |                0.547 |                0.551 |                 0.574 |
| M0          |                0.083 |                0.187 |                 0.33  |          0.771 |          0.73  |           0.676 |                0.483 |                0.503 |                 0.541 |
| M4          |                0.089 |                0.195 |                 0.338 |          0.793 |          0.74  |           0.681 |                0.517 |                0.527 |                 0.554 |
| M5          |                0.091 |                0.2   |                 0.347 |          0.804 |          0.75  |           0.688 |                0.531 |                0.54  |                 0.568 |
| hist_avg    |                0.058 |                0.128 |                 0.224 |          0.537 |          0.493 |           0.451 |                0.339 |                0.346 |                 0.367 |
| oracle      |                0.172 |                0.371 |                 0.61  |          1     |          0.993 |           0.972 |                1     |                1     |                 1     |
| persistence |                0.064 |                0.154 |                 0.294 |          0.704 |          0.67  |           0.634 |                0.371 |                0.415 |                 0.481 |


## 8b. Rebalancing, full stations, proactive (not yet full at t)

| policy      |   minutes_covered@20 |   minutes_covered@50 |   minutes_covered@100 |   precision@20 |   precision@50 |   precision@100 |   share_of_oracle@20 |   share_of_oracle@50 |   share_of_oracle@100 |
|:------------|---------------------:|---------------------:|----------------------:|---------------:|---------------:|----------------:|---------------------:|---------------------:|----------------------:|
| FINAL       |                0.191 |                0.38  |                 0.596 |          0.597 |          0.504 |           0.417 |                0.411 |                0.471 |                 0.607 |
| M0          |                0.16  |                0.33  |                 0.535 |          0.519 |          0.444 |           0.376 |                0.344 |                0.409 |                 0.544 |
| M4          |                0.167 |                0.346 |                 0.558 |          0.534 |          0.465 |           0.391 |                0.359 |                0.429 |                 0.568 |
| M5          |                0.183 |                0.369 |                 0.584 |          0.582 |          0.493 |           0.408 |                0.393 |                0.457 |                 0.594 |
| hist_avg    |                0.13  |                0.243 |                 0.372 |          0.433 |          0.339 |           0.269 |                0.28  |                0.301 |                 0.378 |
| oracle      |                0.465 |                0.807 |                 0.983 |          0.997 |          0.962 |           0.759 |                1     |                1     |                 1     |
| persistence |                0.135 |                0.303 |                 0.503 |          0.447 |          0.408 |           0.35  |                0.289 |                0.376 |                 0.512 |


## 8b. Rebalancing, full stations, all stations

| policy      |   minutes_covered@20 |   minutes_covered@50 |   minutes_covered@100 |   precision@20 |   precision@50 |   precision@100 |   share_of_oracle@20 |   share_of_oracle@50 |   share_of_oracle@100 |
|:------------|---------------------:|---------------------:|----------------------:|---------------:|---------------:|----------------:|---------------------:|---------------------:|----------------------:|
| FINAL       |                0.175 |                0.36  |                 0.578 |          0.697 |          0.616 |           0.523 |                0.473 |                0.518 |                 0.616 |
| M0          |                0.157 |                0.332 |                 0.539 |          0.654 |          0.578 |           0.49  |                0.425 |                0.477 |                 0.573 |
| M4          |                0.159 |                0.339 |                 0.55  |          0.653 |          0.584 |           0.5   |                0.429 |                0.487 |                 0.585 |
| M5          |                0.168 |                0.349 |                 0.566 |          0.682 |          0.601 |           0.514 |                0.453 |                0.501 |                 0.603 |
| hist_avg    |                0.118 |                0.23  |                 0.357 |          0.512 |          0.418 |           0.337 |                0.317 |                0.331 |                 0.38  |
| oracle      |                0.371 |                0.696 |                 0.939 |          1     |          0.983 |           0.881 |                1     |                1     |                 1     |
| persistence |                0.142 |                0.316 |                 0.519 |          0.616 |          0.56  |           0.471 |                0.383 |                0.453 |                 0.552 |


## 9. Fleet simulation driven by each forecast (FINAL)

10 trucks x 20 bikes, decisions every 15 min, Greedy by bikes moved per minute, trips up to 30 min, 150 km per scene. 40 scenes: 15 test days x (07:00-10:30, 12:00-15:30, 17:00-20:30), less the scenes with a data gap (all of 11-19, 11-25 07:00 and 12:00). Stockout = station-minutes empty or full. Oracle = the real future at that horizon.

| policy      |   scenes |   empty_min |   full_min |   stockout_min |   reduction_vs_none |   reduction_vs_persistence |   wins_vs_persistence |   bikes_moved |   fleet_km |
|:------------|---------:|------------:|-----------:|---------------:|--------------------:|---------------------------:|----------------------:|--------------:|-----------:|
| none        |       40 |      827855 |     313005 |    1.14086e+06 |              0      |                    -0.0232 |                     4 |             0 |       0    |
| persistence |       40 |      825380 |     289655 |    1.11504e+06 |              0.0226 |                     0      |                     0 |         72568 |    3711.02 |
| lgbm_h15    |       40 |      820450 |     286985 |    1.10744e+06 |              0.0293 |                     0.0068 |                    29 |         71096 |    3835.39 |
| lgbm_h30    |       40 |      815290 |     284465 |    1.09976e+06 |              0.036  |                     0.0137 |                    32 |         69109 |    4114.72 |
| lgbm_h60    |       40 |      810700 |     282355 |    1.09306e+06 |              0.0419 |                     0.0197 |                    33 |         64726 |    4698.09 |
| oracle_h15  |       40 |      818940 |     283850 |    1.10279e+06 |              0.0334 |                     0.011  |                    34 |         72250 |    3653.05 |
| oracle_h30  |       40 |      813380 |     282870 |    1.09625e+06 |              0.0391 |                     0.0168 |                    36 |         72223 |    3712.44 |
| oracle_h60  |       40 |      810870 |     283540 |    1.09441e+06 |              0.0407 |                     0.0185 |                    34 |         70496 |    3676.54 |


## 9b. Fleet simulation: reduction vs no trucks, by period

| policy      |   07:00 |   12:00 |   17:00 |
|:------------|--------:|--------:|--------:|
| lgbm_h15    |  0.0304 |  0.0404 |  0.0199 |
| lgbm_h30    |  0.038  |  0.0443 |  0.0282 |
| lgbm_h60    |  0.0455 |  0.0445 |  0.0372 |
| none        |  0      |  0      |  0      |
| oracle_h15  |  0.0303 |  0.0455 |  0.0266 |
| oracle_h30  |  0.0412 |  0.0456 |  0.0325 |
| oracle_h60  |  0.0439 |  0.043  |  0.0365 |
| persistence |  0.0148 |  0.0412 |  0.0146 |
