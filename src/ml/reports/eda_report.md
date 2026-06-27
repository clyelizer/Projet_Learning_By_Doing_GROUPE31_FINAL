# Rapport EDA — AgroScan ML Pipeline

**Date** : 2026-06-26  
**Bases analysées** : 3  

## Dataset : soil_data

| Attribut | Valeur |
|---|---|
| Dimensions | 2,109 × 9 |
| Doublons | 0 |
| Mémoire | 0.14 MB |

### Schéma

| Colonne | Type Python | Manquantes (%) |
|---|---|---|
| longitude | float64 | 0.0% (0) |
| latitude | float64 | 0.0% (0) |
| start_date | datetime64[us] | 0.0% (0) |
| end_date | datetime64[us] | 0.0% (0) |
| nitrogen_total | float64 | 0.0% (0) |
| phosphorus_extractable | float64 | 0.0% (0) |
| potassium_extractable | float64 | 0.0% (0) |
| electrical_conductivity | float64 | 0.0% (0) |
| ph | float64 | 0.0% (0) |

### Statistiques descriptives

|                         |   count | mean                | min                 | 25%                 | 50%                 | 75%                 | max                 |        std |    skew |   kurtosis |
|:------------------------|--------:|:--------------------|:--------------------|:--------------------|:--------------------|:--------------------|:--------------------|-----------:|--------:|-----------:|
| longitude               |    2109 | 7.970098511142722   | 4.4303              | 6.36402             | 8.31295             | 9.1544              | 11.71565            |   1.85099  |  -0.154 |     -0.727 |
| latitude                |    2109 | 9.781890241820768   | 8.03907             | 9.1279              | 9.64618             | 10.28329            | 11.61652            |   0.902294 |   0.267 |     -0.694 |
| start_date              |    2109 | 2008-01-01 00:00:00 | 2008-01-01 00:00:00 | 2008-01-01 00:00:00 | 2008-01-01 00:00:00 | 2008-01-01 00:00:00 | 2008-01-01 00:00:00 | nan        | nan     |    nan     |
| end_date                |    2109 | 2018-12-31 00:00:00 | 2018-12-31 00:00:00 | 2018-12-31 00:00:00 | 2018-12-31 00:00:00 | 2018-12-31 00:00:00 | 2018-12-31 00:00:00 | nan        | nan     |    nan     |
| nitrogen_total          |    2109 | 0.6470659626837364  | 0.0837373           | 0.369145            | 0.551958            | 0.827278            | 2.57264             |   0.370615 |   1.29  |      1.891 |
| phosphorus_extractable  |    2109 | 6.178336786154576   | 0.898422            | 3.39155             | 4.97554             | 7.59102             | 45.541              |   4.31341  |   2.432 |     10.479 |
| potassium_extractable   |    2109 | 97.45058882882883   | 2.92605             | 60.5908             | 90.402              | 129.243             | 358.2               |  54.9727   |   0.837 |      0.807 |
| electrical_conductivity |    2109 | 0.6709864215267901  | 0.19179             | 0.497483            | 0.640053            | 0.801802            | 2.06869             |   0.236122 |   0.959 |      1.499 |
| ph                      |    2109 | 6.0190906116642955  | 4.78618             | 5.75296             | 6.01539             | 6.28825             | 7.9454              |   0.4088   |   0.115 |      0.291 |

### Outliers (méthode IQR × 1.5)

|                         |   count |   pct |   lower |   upper |
|:------------------------|--------:|------:|--------:|--------:|
| longitude               |       0 |  0    |    2.18 |   13.34 |
| latitude                |       0 |  0    |    7.39 |   12.02 |
| nitrogen_total          |      75 |  3.56 |   -0.32 |    1.51 |
| phosphorus_extractable  |     132 |  6.26 |   -2.91 |   13.89 |
| potassium_extractable   |      43 |  2.04 |  -42.39 |  232.22 |
| electrical_conductivity |      49 |  2.32 |    0.04 |    1.26 |
| ph                      |      23 |  1.09 |    4.95 |    7.09 |

---

## Dataset : Base_Cultures_Filtree

| Attribut | Valeur |
|---|---|
| Dimensions | 239 × 20 |
| Doublons | 0 |
| Mémoire | 0.13 MB |

### Schéma

| Colonne | Type Python | Manquantes (%) |
|---|---|---|
| Pays | str | 0.0% (0) |
| Culture | str | 0.0% (0) |
| N_sol_g_kg | float64 | 0.0% (0) |
| P_sol_mg_kg | float64 | 0.0% (0) |
| K_sol_mg_kg | float64 | 0.0% (0) |
| pH | float64 | 0.0% (0) |
| Humidite_sol_pct | float64 | 0.0% (0) |
| Temperature_C | float64 | 0.0% (0) |
| pH_Statut | str | 0.0% (0) |
| Classe_Humidite | str | 0.0% (0) |
| Zone_Thermique | str | 0.0% (0) |
| Type_Engrais | str | 0.0% (0) |
| N_pct_engrais | float64 | 0.0% (0) |
| P_pct_engrais | float64 | 0.0% (0) |
| K_pct_engrais | float64 | 0.0% (0) |
| N_recommande_kg_ha | int64 | 0.0% (0) |
| P_recommande_kg_ha | int64 | 0.0% (0) |
| K_recommande_kg_ha | int64 | 0.0% (0) |
| Quantite_totale_engrais_kg_ha | int64 | 0.0% (0) |
| EC_dS_m | float64 | 0.0% (0) |

### Statistiques descriptives

|                               |   count |    mean |     std |    min |     25% |     50% |     75% |     max |   skew |   kurtosis |
|:------------------------------|--------:|--------:|--------:|-------:|--------:|--------:|--------:|--------:|-------:|-----------:|
| N_sol_g_kg                    |     239 |   0.601 |   0.199 |  0.162 |   0.455 |   0.584 |   0.731 |   1.202 |  0.268 |     -0.244 |
| P_sol_mg_kg                   |     239 |   6.827 |   2.594 |  0.438 |   5.012 |   6.995 |   8.547 |  13.504 | -0.094 |     -0.228 |
| K_sol_mg_kg                   |     239 | 108.48  |  29.163 | 22.273 |  90.236 | 108.962 | 130.696 | 192.149 | -0.081 |     -0.098 |
| pH                            |     239 |   6.106 |   0.299 |  5.276 |   5.869 |   6.161 |   6.339 |   6.762 | -0.384 |     -0.497 |
| Humidite_sol_pct              |     239 |  20.355 |   2.815 | 12.713 |  18.708 |  20.312 |  22.113 |  28.899 |  0.113 |      0.144 |
| Temperature_C                 |     239 |  22.168 |   3.777 | 13.25  |  19.42  |  21.62  |  24.355 |  32.12  |  0.471 |     -0.316 |
| N_pct_engrais                 |     239 |  29.358 |   7.64  | 14.29  |  25     |  29.27  |  33.33  |  50     |  0.447 |      2.076 |
| P_pct_engrais                 |     239 |  30.777 |   5.098 | 25     |  29.27  |  29.27  |  33.33  |  42.86  |  1.083 |      0.787 |
| K_pct_engrais                 |     239 |  39.863 |   6.756 | 25     |  33.33  |  41.46  |  42.86  |  50     | -0.31  |     -0.356 |
| N_recommande_kg_ha            |     239 | 104.285 |  43.409 | 20     |  80     | 100     | 150     | 200     |  0.129 |     -0.242 |
| P_recommande_kg_ha            |     239 |  49.569 |  22.102 |  0     |  40     |  50     |  60     | 100     |  0.34  |      0.087 |
| K_recommande_kg_ha            |     239 |  99.879 |  52.124 | 15     |  60     | 100     | 140     | 300     |  1.135 |      1.74  |
| Quantite_totale_engrais_kg_ha |     239 | 253.732 | 108.062 | 64     | 180     | 240     | 323     | 600     |  0.694 |      0.223 |
| EC_dS_m                       |     239 |   0.661 |   0.123 |  0.324 |   0.58  |   0.662 |   0.736 |   1.041 |  0.098 |      0.261 |

### Outliers (méthode IQR × 1.5)

|                               |   count |   pct |   lower |   upper |
|:------------------------------|--------:|------:|--------:|--------:|
| N_sol_g_kg                    |       1 |  0.42 |    0.04 |    1.14 |
| P_sol_mg_kg                   |       0 |  0    |   -0.29 |   13.85 |
| K_sol_mg_kg                   |       2 |  0.84 |   29.55 |  191.39 |
| pH                            |       0 |  0    |    5.16 |    7.04 |
| Humidite_sol_pct              |       3 |  1.26 |   13.6  |   27.22 |
| Temperature_C                 |       1 |  0.42 |   12.02 |   31.76 |
| N_pct_engrais                 |      15 |  6.28 |   12.51 |   45.82 |
| P_pct_engrais                 |      25 | 10.46 |   23.18 |   39.42 |
| K_pct_engrais                 |       0 |  0    |   19.03 |   57.16 |
| N_recommande_kg_ha            |       0 |  0    |  -25    |  255    |
| P_recommande_kg_ha            |      20 |  8.37 |   10    |   90    |
| K_recommande_kg_ha            |       4 |  1.67 |  -60    |  260    |
| Quantite_totale_engrais_kg_ha |       4 |  1.67 |  -34.5  |  537.5  |
| EC_dS_m                       |       5 |  2.09 |    0.35 |    0.97 |

---

## Dataset : base_reference_agricole

| Attribut | Valeur |
|---|---|
| Dimensions | 41 × 24 |
| Doublons | 0 |
| Mémoire | 0.01 MB |

### Schéma

| Colonne | Type Python | Manquantes (%) |
|---|---|---|
| culture | str | 0.0% (0) |
| nom_scientifique | str | 0.0% (0) |
| zone | str | 0.0% (0) |
| pH_min | float64 | 0.0% (0) |
| pH_max | float64 | 0.0% (0) |
| pH_optimal | float64 | 0.0% (0) |
| temperature_min | float64 | 0.0% (0) |
| temperature_max | int64 | 0.0% (0) |
| temperature_optimal | object | 100.0% (41) |
| precipitation_min | int64 | 0.0% (0) |
| precipitation_max | int64 | 0.0% (0) |
| precipitation_optimal | object | 100.0% (41) |
| N_min | int64 | 0.0% (0) |
| N_max | int64 | 0.0% (0) |
| N_optimal | int64 | 0.0% (0) |
| P2O5_min | int64 | 0.0% (0) |
| P2O5_max | int64 | 0.0% (0) |
| P2O5_optimal | int64 | 0.0% (0) |
| K2O_min | int64 | 0.0% (0) |
| K2O_max | int64 | 0.0% (0) |
| K2O_optimal | int64 | 0.0% (0) |
| humidite_min | float64 | 63.41% (26) |
| humidite_max | float64 | 63.41% (26) |
| humidite_optimal | float64 | 63.41% (26) |

### Statistiques descriptives

|                   |   count |     mean |      std |   min |    25% |    50% |     75% |     max |   skew |   kurtosis |
|:------------------|--------:|---------:|---------:|------:|-------:|-------:|--------:|--------:|-------:|-----------:|
| pH_min            |      41 |    5.41  |    0.457 |   4.5 |   5    |    5.5 |    5.51 |    6.01 | -0.587 |     -0.263 |
| pH_max            |      41 |    7.028 |    0.59  |   5.5 |   6.5  |    7   |    7.5  |    8.87 |  0.595 |      1.781 |
| pH_optimal        |      41 |    6.218 |    0.424 |   5   |   6    |    6.2 |    6.5  |    7.43 | -0.01  |      1.867 |
| temperature_min   |      41 |   19.141 |    4.311 |   8.8 |  16    |   20   |   22    |   27    | -0.575 |     -0.004 |
| temperature_max   |      41 |   29.585 |    5.157 |  20   |  27    |   30   |   35    |   42    |  0     |     -0.394 |
| precipitation_min |      41 |  585.098 |  398.615 |  40   | 400    |  500   |  800    | 1500    |  0.708 |     -0.042 |
| precipitation_max |      41 | 1241.37  | 1007.19  |  60   | 600    | 1000   | 2000    | 4000    |  1.105 |      1.072 |
| N_min             |      41 |   65.317 |   47.139 |   0   |  30    |   60   |  100    |  200    |  0.655 |      0.43  |
| N_max             |      41 |  128.024 |   80.61  |  25   |  60    |  120   |  160    |  400    |  1.123 |      2.027 |
| N_optimal         |      41 |   96.659 |   62.963 |  20   |  45    |  100   |  125    |  300    |  0.978 |      1.512 |
| P2O5_min          |      41 |   54.78  |   59.333 |  10   |  23    |   40   |   50    |  275    |  2.823 |      8.267 |
| P2O5_max          |      41 |   94.951 |   66.973 |  20   |  60    |   80   |  100    |  332    |  2.471 |      6.522 |
| P2O5_optimal      |      41 |   74.927 |   62.717 |  15   |  42    |   60   |   80    |  304    |  2.719 |      7.658 |
| K2O_min           |      41 |   83.829 |   64.245 |   0   |  30    |   80   |  120    |  235    |  0.767 |     -0.221 |
| K2O_max           |      41 |  150.439 |  114.62  |  18   |  60    |  150   |  200    |  600    |  1.574 |      4.462 |
| K2O_optimal       |      41 |  117.098 |   86.327 |  10   |  42    |  110   |  175    |  400    |  1.018 |      1.294 |
| humidite_min      |      15 |   64.233 |   22.698 |  18.1 |  47.5  |   75   |   80    |   90    | -0.772 |     -0.622 |
| humidite_max      |      15 |   76.927 |   18.382 |  25   |  69.95 |   84.9 |   87.65 |   95    | -1.78  |      3.756 |
| humidite_optimal  |      15 |   70.587 |   20.065 |  21.6 |  56.25 |   80   |   83.85 |   92.5  | -1.117 |      0.873 |

### Outliers (méthode IQR × 1.5)

|                   |   count |   pct |    lower |   upper |
|:------------------|--------:|------:|---------:|--------:|
| pH_min            |       0 |  0    |     4.24 |    6.28 |
| pH_max            |       0 |  0    |     5    |    9    |
| pH_optimal        |       2 |  4.88 |     5.25 |    7.25 |
| temperature_min   |       0 |  0    |     7    |   31    |
| temperature_max   |       0 |  0    |    15    |   47    |
| precipitation_min |       2 |  4.88 |  -200    | 1400    |
| precipitation_max |       0 |  0    | -1500    | 4100    |
| N_min             |       0 |  0    |   -75    |  205    |
| N_max             |       1 |  2.44 |   -90    |  310    |
| N_optimal         |       1 |  2.44 |   -75    |  245    |
| P2O5_min          |       5 | 12.2  |   -17.5  |   90.5  |
| P2O5_max          |       5 | 12.2  |     0    |  160    |
| P2O5_optimal      |       5 | 12.2  |   -15    |  137    |
| K2O_min           |       0 |  0    |  -105    |  255    |
| K2O_max           |       1 |  2.44 |  -150    |  410    |
| K2O_optimal       |       1 |  2.44 |  -157.5  |  374.5  |
| humidite_min      |       0 |  0    |    -1.25 |  128.75 |
| humidite_max      |       1 |  2.44 |    43.4  |  114.2  |
| humidite_optimal  |       0 |  0    |    14.85 |  125.25 |

---
