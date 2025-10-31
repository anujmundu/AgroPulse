from flask import Flask, request, render_template
import pandas as pd
import json
import os

app = Flask(__name__)

# Load crop data
crop_df = pd.read_csv('data/Crop_MESTA_Area_in_Hectares_Production_in_Tonnes_Yield_in_Kgs_Hectare.csv')

# Load temperature data
temp_df = pd.read_csv('data/TEMP_ANNUAL_SEASONAL_MEAN.csv')

# Load PM-KISAN data
with open('data/pmkisan_anugul.json') as f:
    pmkisan_raw = json.load(f)

pmkisan_df = pd.DataFrame(pmkisan_raw['Table'])

# Dropdown options
district_options = sorted(crop_df['District Name'].dropna().unique())
year_options = sorted(temp_df['YEAR'].dropna().astype(int).unique())

# Crop area comparison
def compare_crop_area(d1, d2):
    col = 'All Seasons_AreaAfter bund correction factor'
    df1 = crop_df[crop_df['District Name'] == d1]
    df2 = crop_df[crop_df['District Name'] == d2]
    area1 = float(df1[col].sum())
    area2 = float(df2[col].sum())
    return {'districts': [d1, d2], 'areas': [area1, area2]}

# Temperature trend
def get_temperature_trend(start, end):
    df = temp_df[(temp_df['YEAR'] >= int(start)) & (temp_df['YEAR'] <= int(end))]
    df = df[['YEAR', 'ANNUAL']].dropna()
    df['YEAR'] = df['YEAR'].astype(int)
    df['ANNUAL'] = df['ANNUAL'].astype(float)
    return df

# Rainfall trend from Excel
def get_rainfall_trend(district, start_year, end_year):
    path = 'data/District_Rainfall_Normal_0.xls'
    if not os.path.exists(path):
        print("Rainfall file not found at:", path)
        return pd.DataFrame()

    df = pd.read_excel(path)
    df.columns = df.columns.str.strip().str.upper()

    expected_cols = ['DISTRICT', 'YEAR', 'SEASON', 'RAINFALL']
    if not all(col in df.columns for col in expected_cols):
        print("Missing expected columns in rainfall file:", df.columns.tolist())
        return pd.DataFrame()

    df = df[
        (df['DISTRICT'] == district.upper()) &
        (df['YEAR'] >= int(start_year)) &
        (df['YEAR'] <= int(end_year)) &
        (df['SEASON'] == 'ANNUAL')
    ]
    df = df[['YEAR', 'RAINFALL']].dropna()
    df['YEAR'] = df['YEAR'].astype(int)
    df['RAINFALL'] = df['RAINFALL'].astype(float)
    return df

# PM-KISAN gender support
def get_gender_support():
    grouped = pmkisan_df.groupby(['RevenueVillageName', 'Gender'])['TOTAL'].sum().unstack(fill_value=0).reset_index()
    return grouped

# Subsidy impact modeling
def model_subsidy_impact():
    crop_summary = crop_df.groupby('District Name')['All Seasons_AreaAfter bund correction factor'].sum().reset_index()
    pmkisan_summary = pmkisan_df.groupby('DistrictName')['TOTAL'].sum().reset_index()
    merged = crop_summary.merge(pmkisan_summary, left_on='District Name', right_on='DistrictName', how='inner')
    merged = merged.rename(columns={
        'All Seasons_AreaAfter bund correction factor': 'CropArea',
        'TOTAL': 'Beneficiaries'
    })
    merged['District'] = merged['District Name']
    return merged[['District', 'CropArea', 'Beneficiaries']]

@app.route('/', methods=['GET', 'POST'])
def home():
    crop_data = temp_data = rainfall_data = None
    gender_data = get_gender_support()
    subsidy_data = model_subsidy_impact()
    selected_d1 = selected_d2 = start_year = end_year = None

    if request.method == 'POST':
        selected_d1 = request.form['district1']
        selected_d2 = request.form['district2']
        start_year = request.form['start_year']
        end_year = request.form['end_year']
        crop_data = compare_crop_area(selected_d1, selected_d2)
        temp_data = get_temperature_trend(start_year, end_year)
        rainfall_data = get_rainfall_trend(selected_d1, start_year, end_year)

    return render_template(
        'index.html',
        district_options=district_options,
        year_options=year_options,
        crop_data=crop_data,
        temp_data=temp_data,
        rainfall_data=rainfall_data,
        gender_data=gender_data,
        subsidy_data=subsidy_data,
        selected_d1=selected_d1,
        selected_d2=selected_d2,
        start_year=start_year,
        end_year=end_year
    )

if __name__ == '__main__':
    app.run(debug=True)
