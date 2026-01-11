"""計算処理のドメイン層"""
import pandas as pd
import numpy as np
from typing import Dict


class FlowRateCalculator:
    """転出率・分配率などの計算を行うクラス"""

    @staticmethod
    def calculate_flow_rates(df: pd.DataFrame) -> pd.DataFrame:
        """
        転出率と分配率を計算
        
        Args:
            df: 転入者、転出者、常住者、国内からの転入者を含むデータフレーム
        
        Returns:
            転出率と分配率が追加されたデータフレーム
        """
        df = df.copy()
        total_inflow_pool = df['国内からの転入者'].sum()
        df['転出率'] = df['転出者'] / df['常住者'].replace(0, np.nan)
        df['分配率'] = df['国内からの転入者'] / total_inflow_pool
        return df

    @staticmethod
    def calculate_influence_rate(
        df: pd.DataFrame,
        dist_col: str,
        suffix: str,
        threshold: float
    ) -> pd.DataFrame:
        """
        駅距離に基づく影響率を計算
        
        Args:
            df: 駅距離データを含むデータフレーム
            dist_col: 距離カラム名
            suffix: サフィックス（main/top10）
            threshold: 閾値距離
        
        Returns:
            駅距離分配率が追加されたデータフレーム
        """
        df = df.copy()
        score_col = f'score_{suffix}'
        df[score_col] = np.maximum(0, 1 - (df[dist_col] / threshold))
        group_sum = df.groupby('市区町村名')[score_col].transform('sum')
        df[f'駅距離分配率_{suffix}'] = np.where(group_sum > 0, df[score_col] / group_sum, 0)
        return df.drop(columns=[score_col])

    @staticmethod
    def calculate_future_inflow_by_year(
        df: pd.DataFrame,
        years: List[int]
    ) -> pd.DataFrame:
        """
        各年の将来流入人口を計算
        
        Args:
            df: 転出率、分配率、将来人口を含むデータフレーム
            years: 計算対象の年リスト
        
        Returns:
            各年の転出数と転入数が追加されたデータフレーム
        """
        df = df.copy()
        for year in years:
            col_year = f'{year}年'
            # 転出数 = その年の人口 × 基準年の転出率
            df[f'転出数_{col_year}'] = df['転出率'].astype(float) * df[col_year].astype(float)

            # その年の全国（あるいは対象地域内）の総転出数をプールし、分配率で再配分
            yearly_pool = df[f'転出数_{col_year}'].sum()
            df[f'転入数_{col_year}'] = df['分配率'] * yearly_pool
        return df


class RedistributionCalculator:
    """人口増減に基づく再配分計算を行うクラス"""

    @staticmethod
    def apply_weighted_redistribution(
        df: pd.DataFrame,
        flow_col: str,
        rate: float
    ) -> pd.DataFrame:
        """
        人口増減を考慮した重み付き再配分を適用
        
        Args:
            df: 流入人口と人口増減差分を含むデータフレーム
            flow_col: 流入人口カラム名
            rate: 再配分率
        
        Returns:
            再配分後の流入人口が追加されたデータフレーム
        """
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
