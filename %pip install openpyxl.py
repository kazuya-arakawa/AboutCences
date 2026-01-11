%pip install openpyxl
%pip install geopandas
%pip install japanize-matplotlib

import pandas as pd
import geopandas as gpd
import numpy as np
import matplotlib.pyplot as plt
import glob
import os

import pandas as pd
import numpy as np
import os

# ==========================================
# 1. 設定・定数
# ==========================================
BASE_DIR = '/Workspace/trb_ws/pj/nkdx/jyutaku_jyuyo'
PATHS = {
    'census_xlsx': f'{BASE_DIR}/data/population_data/全国_市町村_2020国勢調査転入出数.xlsx',
    'future_pop_xlsx': f'{BASE_DIR}/data/population_data/全国_市町村_将来人口予測.xlsx',
    'output_csv': f'{BASE_DIR}/results/市区町村将来流入人口/全国_市区町村_将来流入人口.csv'
}

# カラム名マッピング（可読性向上のため）
COLUMN_MAPPING = {
    '0R1_（再掲）転入': '転入者',
    '1R1_（再掲）転出': '転出者',
    '0022_国外から': '国外からの転入者',
    '0_常住者（現住地による人口）': '常住者',
    '004_移動状況「不詳」': '移動状況不詳者',
    '003_5年前の常住市区町村「不詳」': '居住地不詳者'
}

# ==========================================
# 2. 汎用関数
# ==========================================
def load_census_excel(path, header_indices, data_start_row):
    """
    複雑なヘッダーを持つ国勢調査Excelを読み込む
    header_indices: [ (行番号, 列範囲), (行番号, 列範囲) ] のリスト
    """
    df_raw = pd.read_excel(path, header=None, engine='openpyxl')

    # 複数行に分散しているヘッダーを結合してリスト化
    new_columns = []
    for row_idx, col_slice in header_indices:
        new_columns.extend(list(df_raw.iloc[row_idx, col_slice]))

    df = df_raw.iloc[data_start_row:, :len(new_columns)].copy()
    df.columns = new_columns
    return df.replace('-', np.nan)

def convert_to_numeric(df, target_columns):
    """指定されたカラムを数値型に一括変換"""
    for col in target_columns:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors='coerce').fillna(0)
    return df

# ==========================================
# 3. メイン処理ルーチン
# ==========================================

# --- 3.1 市町村レベルの転入・転出データの整形 ---
# ヘッダー構成: 9行目の0-5列と、7行目の5列目以降を結合
df_town = load_census_excel(
    PATHS['census_xlsx'], 
    header_indices=[(9, slice(0, 5)), (7, slice(5, None))], 
    data_start_row=10
)

# 数値変換とフィルタリング
df_town = convert_to_numeric(df_town, df_town.columns[5:])
query = (
    (df_town['男女'] == '0_総数') & 
    (df_town['年齢'] == '00_総数') & 
    (~df_town['地域識別コード'].isin(['1', 'a']))
)
df_town = df_town[query].copy()

# カラムのリネームと計算
for old_col, new_col in COLUMN_MAPPING.items():
    df_town[new_col] = pd.to_numeric(df_town[old_col], errors='coerce').fillna(0)

df_town['国内からの転入者'] = df_town['転入者'] - df_town['国外からの転入者']
df_town['地域名コード'] = df_town['地域名'].str[:5]

# 転出率・分配率の算出
total_inflow_pool = df_town['国内からの転入者'].sum()
df_town['転出率'] = df_town['転出者'] / df_town['常住者'].replace(0, np.nan)
df_town['分配率'] = df_town['国内からの転入者'] / total_inflow_pool

print(f"検算: 転入ベースプール={total_inflow_pool:.0f}, 転出合計={df_town['転出者'].sum():.0f}")

# --- 3.2 将来人口予測データの処理 ---
# ヘッダー構成: 2行目の0-4列と、3行目の4-11列を結合
df_future = pd.read_excel(PATHS['future_pop_xlsx'], dtype=str, header=None)
pop_cols = list(df_future.iloc[3, 0:4]) + list(df_future.iloc[4, 4:11])
df_future_clean = df_future.iloc[4:, :11].copy()
df_future_clean.columns = pop_cols

# コードの整形とフィルタリング
df_future_clean['コード'] = df_future_clean['コード'].str.zfill(5)
df_future_clean = df_future_clean[~df_future_clean['市などの別'].isin(['1', 'a'])].copy()

# --- 3.3 データ結合と将来推計計算 ---
df_merged = pd.merge(
    df_town, df_future_clean, 
    left_on='地域名コード', right_on='コード', how='inner'
).fillna(0)

# 各年の将来流入人口を計算
for year in [2020 + i * 5 for i in range(7)]:
    col_year = f'{year}年'
    # 転出数 = その年の人口 × 基準年の転出率
    df_merged[f'転出数_{col_year}'] = df_merged['転出率'].astype(float) * df_merged[col_year].astype(float)

    # その年の全国（あるいは対象地域内）の総転出数をプールし、分配率で再配分
    yearly_pool = df_merged[f'転出数_{col_year}'].sum()
    df_merged[f'転入数_{col_year}'] = df_merged['分配率'] * yearly_pool

# --- 3.4 結果の出力 ---
df_merged.to_csv(PATHS['output_csv'], index=False, encoding='utf-8-sig')
print(f"処理完了: {PATHS['output_csv']}")
display(df_merged.head(5))


import pandas as pd
import numpy as np
import geopandas as gpd
import os
import glob

def process_town_population(
    area,
    base_dir='/Workspace/trb_ws/pj/nkdx',
    jyutaku_dir='/Workspace/trb_ws/pj/nkdx/jyutaku_jyuyo',
    threshold_dist=800,
    redistribution_rate=0.5,
    weights={'pop': 0.8, 'main': 0.2, 'top10': 0.2}
):

    # --- 町丁目将来人口予測データ作成 ---
    input_dir = f'{base_dir}/task2_labor_pred/data/将来人口推計_小地域/{area}/町丁目'
    output_path = f'{jyutaku_dir}/results/町丁目将来人口/{area}_町丁目_将来人口予測.csv'

    def clean_multi_index_columns(df):
        lvl0 = pd.Series(df.columns.get_level_values(0))
        lvl1 = pd.Series(df.columns.get_level_values(1))
        lvl0_clean = lvl0.mask(lvl0.str.contains('Unnamed') | lvl0.isna()).ffill()
        new_columns = []
        for l0, l1 in zip(lvl0_clean, lvl1):
            l1_str = str(l1)
            if l1_str and l1_str not in ['nan', 'None', ''] and not l1_str.startswith('Unnamed'):
                new_columns.append(f"{l0}_{l1}")
            else:
                new_columns.append(l0)
        if not pd.Index(new_columns).is_unique:
            if len(new_columns) >= 3 and new_columns[-1] == '令和2年':
                new_columns[-3:] = ['令和2年_外国人', '令和2年_外国人_総数', '令和2年_外国人_日本人比']
        df.columns = new_columns
        return df

    def generate_town_key(row):
        city_code = str(row['市区町村コード'])
        town_code = str(int(float(row['町丁字コード']))) if pd.notna(row['町丁字コード']) else "0"
        zfill_len = 4 if row['地域識別番号'] == 2 else 6
        return city_code + town_code.zfill(zfill_len)

    def main_process():
        search_pattern = os.path.join(input_dir, "*.csv")
        file_list = glob.glob(search_pattern)
        if not file_list:
            print(f"❌ ファイルが見つかりません: {input_dir}")
            return
        all_dfs = []
        prefix = f'人口・世帯予測結果_{area}'
        for file_path in file_list:
            try:
                city_name = os.path.basename(file_path).replace(prefix, '').replace('.csv', '')
                df = pd.read_csv(file_path, header=[0, 1], encoding='CP932')
                df = clean_multi_index_columns(df)
                df.insert(4, '市区町村名', city_name)
                all_dfs.append(df)
            except Exception as e:
                print(f"⚠️ エラー発生 ({os.path.basename(file_path)}): {e}")
        if not all_dfs:
            return
        combined_df = pd.concat(all_dfs, ignore_index=True)
        combined_df = combined_df[combined_df['市区町村コード'].astype(str) != '総数'].copy()
        combined_df['KEY'] = combined_df.apply(generate_town_key, axis=1)
        target_cols = ['令和22年（人口・総数）_総数', '令和2年（人口・総数）_総数']
        for col in target_cols:
            combined_df[col] = pd.to_numeric(combined_df[col], errors='coerce').fillna(0)
        combined_df['R22_R2差分'] = combined_df['令和22年（人口・総数）_総数'] - combined_df['令和2年（人口・総数）_総数']
        combined_df.to_csv(output_path, index=False, encoding='utf-8-sig')
        print(f"✅ 完了: {area}の結果を保存しました -> {output_path}")
        return combined_df

    df_future_pop = main_process()

    # --- 町丁目将来流入人口予測 ---
    base = jyutaku_dir
    paths = {
        'machi_chome_actual': f'{base}/data/population_data/{area}/{area}_町丁目_2020国勢調査人口.csv',
        'future_pop_machi': f'{base}/results/町丁目将来人口/{area}_町丁目_将来人口予測.csv',
        'future_inflow_city': f'{base}/results/市区町村将来流入人口/全国_市区町村_将来流入人口.csv',
        'geo_main': f'{base}/data/geo_data/{area}/center_to_station_{area}_投影座標系.geojsons',
        'geo_top10': f'{base}/data/geo_data/{area}/center_to_top10station_{area}_投影座標系.geojsons',
        'output_dir': f'{base}/results/町丁目将来流入人口/X{weights['pop']}Y{threshold_dist}Z{redistribution_rate}'
    }

    def load_machi_chome_actual(path):
        df = pd.read_csv(path, encoding='cp932', skiprows=3)
        df.iloc[:, 12:] = df.iloc[:, 12:].apply(pd.to_numeric, errors='coerce')
        df = df[df['男女'] == '総数'].copy()
        df['key'] = df['市区町村コード'].astype(str) + df['町丁字コード'].astype(str)
        target_cols = ['自市内他区から', '県内他市町村から', '他県から']
        df['2020年流入実績'] = df[target_cols].sum(axis=1)
        return df[['key', '2020年流入実績']]

    def calculate_influence_rate(df, dist_col, suffix, threshold):
        df = df.copy()
        score_col = f'score_{suffix}'
        df[score_col] = np.maximum(0, 1 - (df[dist_col] / threshold))
        group_sum = df.groupby('市区町村名')[score_col].transform('sum')
        df[f'駅距離分配率_{suffix}'] = np.where(group_sum > 0, df[score_col] / group_sum, 0)
        return df.drop(columns=[score_col])

    def apply_weighted_redistribution(df, flow_col, rate):
        df = df.copy()
        diff_col = 'R22_R2差分'
        mask_neg = df[diff_col] < 0
        contribution = (df.loc[mask_neg, diff_col].abs() * rate).clip(upper=df.loc[mask_neg, flow_col])
        df.loc[mask_neg, 'pool_contribution'] = contribution
        mask_pos = df[diff_col] > 0
        total_diff_pos = df.loc[mask_pos, diff_col].sum()
        df['dist_ratio'] = 0.0
        if total_diff_pos > 0:
            df.loc[mask_pos, 'dist_ratio'] = df.loc[mask_pos, diff_col] / total_diff_pos
        total_pool = df['pool_contribution'].sum()
        df[f'{flow_col}_人口増減調整'] = (
            df[flow_col] - df['pool_contribution'].fillna(0) + (df['dist_ratio'] * total_pool)
        )
        return df.drop(columns=['pool_contribution', 'dist_ratio'])

    df_actual = load_machi_chome_actual(paths['machi_chome_actual'])
    df_future_machi = pd.read_csv(paths['future_pop_machi'], dtype={'KEY': str})
    df_future_city = pd.read_csv(paths['future_inflow_city'])
    df_city_pool = df_future_city[df_future_city['都道府県_y'] == area].copy()
    df_city_pool = df_city_pool.rename(columns={
        '転入数_2020年': '2020プール人口', 
        '転入数_2040年': '2040プール人口'
    })[['市区町村', '2020プール人口', '2040プール人口']]
    df_base = df_future_machi.merge(df_actual, left_on='KEY', right_on='key', how='left')
    df_base = df_base.merge(df_city_pool, left_on='市区町村名', right_on='市区町村', how='left')
    # 駅距離データ
    gdf_main = gpd.read_file(paths['geo_main']).rename(columns={'HubDist': '駅距離_main'})
    gdf_main = gdf_main[(gdf_main['KIGO_E'] == "E1") | (gdf_main['KIGO_E'].isnull())]
    gdf_top10 = gpd.read_file(paths['geo_top10']).rename(columns={'HubDist': '駅距離_top10'})
    gdf_top10 = gdf_top10[(gdf_top10['KIGO_E'] == "E1") | (gdf_top10['KIGO_E'].isnull())]
    gdf_top10 = gdf_top10[['KEY_CODE', '駅距離_top10']]
    df_geo = gdf_main.merge(gdf_top10, on='KEY_CODE', how='left')
    df_merged = df_geo.merge(df_base, left_on='KEY_CODE', right_on='KEY', how='inner')
    for sfx in ['main', 'top10']:
        df_merged = calculate_influence_rate(df_merged, f'駅距離_{sfx}', sfx, threshold_dist)
    df_merged['2020実績分配率'] = (df_merged['2020年流入実績'] / df_merged['2020プール人口']).fillna(0)
    for sfx in ['main', 'top10']:
        weighted_score = (
            weights['pop'] * df_merged['2020実績分配率'] +
            weights[sfx] * df_merged[f'駅距離分配率_{sfx}']
        )
        city_group_sum = weighted_score.groupby(df_merged['市区町村名']).transform('sum').replace(0, np.nan)
        df_merged[f'final_rate_{sfx}'] = (weighted_score / city_group_sum).fillna(0)
        df_merged[f'実駅_{sfx}_流入人口'] = df_merged['2040プール人口'] * df_merged[f'final_rate_{sfx}']
    df_final = apply_weighted_redistribution(df_merged, '実駅_main_流入人口', redistribution_rate)
    df_final = apply_weighted_redistribution(df_final, '実駅_top10_流入人口', redistribution_rate)

    # NOTE:何らかの理由でデータ欠損が発生した場合、QGIS上の表示を担保するためnullがあれば0で置き換え
    # TODO:計算ミスに気づきにくくなるためあくまで暫定処理、あとで修正予定
    df_final = df_final.fillna(0)

    # 流入人口差分計算
    df_final['2040予測-2020実績流入人口'] = df_final['実駅_top10_流入人口_人口増減調整'] - df_final['2020年流入実績']
    output_cols = [
        'KEY', '町丁字名', '市区町村名', '令和2年（人口・総数）_総数', '令和22年（人口・総数）_総数',
        'R22_R2差分','2020年流入実績','実駅_main_流入人口_人口増減調整', '実駅_top10_流入人口_人口増減調整','2040予測-2020実績流入人口',
        '2020プール人口', '2040プール人口','駅距離分配率_main', '駅距離分配率_top10', 
    ]
    # output pathのフォルダがなければ作る
    os.makedirs((paths['output_dir']), exist_ok=True)

    # 結果保存
    df_final[output_cols].to_csv(paths['output_dir']+'/'+f'{area}_合成分配率_町丁目将来流入人口.csv', index=False, encoding='utf-8-sig')
    # display(df_final[output_cols].head(10)
    print("✅ すべての処理が完了し、結果を保存しました。")
    return df_final[output_cols]

if __name__ == '__main__':
    area_ls = [
    '埼玉県','千葉県','東京都','神奈川県','滋賀県','京都府','大阪府','兵庫県','福岡県',
    ]
    Z = [0.15,0.30,0.50]
    X = [0.5,0.8,0.9]

    for area in area_ls:
        for z in Z:
            for x in X:
                process_town_population(
                    area=area,
                    base_dir='/Workspace/trb_ws/pj/nkdx',
                    jyutaku_dir='/Workspace/trb_ws/pj/nkdx/jyutaku_jyuyo',
                    threshold_dist=800,
                    redistribution_rate=z,
                    weights={'pop': x, 'main': 1-x, 'top10': 1-x}
                )