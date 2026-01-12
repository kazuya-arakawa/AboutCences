"""計算処理のドメイン層"""
import pandas as pd
import numpy as np
from typing import Dict, List

from ..config.column_definitions import StandardColumns


class FlowRateCalculator:
    """転出率・分配率などの計算を行うクラス"""

    @staticmethod
    def calculate_flow_rates(df: pd.DataFrame) -> pd.DataFrame:
        """
        転出率と分配率を計算
        
        Args:
            df: 標準化されたカラム名を持つデータフレーム
                (domestic_inflow, outflow, populationを含む必要があります)
        
        Returns:
            転出率と分配率が追加されたデータフレーム
        """
        df = df.copy()
        total_inflow_pool = df[StandardColumns.DOMESTIC_INFLOW].sum()
        df[StandardColumns.OUTFLOW_RATE] = (
            df[StandardColumns.OUTFLOW] / df[StandardColumns.POPULATION].replace(0, np.nan)
        )
        df[StandardColumns.DISTRIBUTION_RATE] = df[StandardColumns.DOMESTIC_INFLOW] / total_inflow_pool
        return df

    @staticmethod
    def calculate_influence_rate(
        df: pd.DataFrame,
        dist_col: str,
        suffix: str,
        threshold: float,
        region_name_col: str = StandardColumns.REGION_NAME
    ) -> pd.DataFrame:
        """
        駅距離に基づく影響率を計算
        
        Args:
            df: 駅距離データを含むデータフレーム
            dist_col: 距離カラム名（データソース固有のカラム名）
            suffix: サフィックス（main/top10）
            threshold: 閾値距離
            region_name_col: 地域名カラム（デフォルト: region_name）
        
        Returns:
            駅距離分配率が追加されたデータフレーム
        """
        df = df.copy()
        score_col = f'score_{suffix}'
        df[score_col] = np.maximum(0, 1 - (df[dist_col] / threshold))
        group_sum = df.groupby(region_name_col)[score_col].transform('sum')
        df[f'駅距離分配率_{suffix}'] = np.where(group_sum > 0, df[score_col] / group_sum, 0)
        return df.drop(columns=[score_col])

    @staticmethod
    def calculate_future_inflow_by_year(
        df: pd.DataFrame,
        years: List[int],
        source_year_col_format: str = '{year}年'
    ) -> pd.DataFrame:
        """
        各年の将来流入人口を計算
        
        Args:
            df: 標準化されたカラム名を持つデータフレーム
                (outflow_rate, distribution_rate, および将来人口カラムを含む必要があります)
            years: 計算対象の年リスト
            source_year_col_format: データソースの年カラム名フォーマット（デフォルト: '{year}年'）
        
        Returns:
            各年の転出数と転入数が追加されたデータフレーム
        """
        df = df.copy()
        for year in years:
            source_year_col = source_year_col_format.format(year=year)
            
            if source_year_col not in df.columns:
                raise ValueError(
                    f"将来人口カラム '{source_year_col}' が見つかりません。"
                    f"利用可能なカラム: {[col for col in df.columns if str(year) in str(col)][:5]}"
                )
            
            # 転出数 = その年の人口 × 基準年の転出率
            outflow_count_col = f'outflow_count_{year}'
            df[outflow_count_col] = (
                df[StandardColumns.OUTFLOW_RATE].astype(float) * 
                df[source_year_col].astype(float)
            )

            # その年の全国（あるいは対象地域内）の総転出数をプールし、分配率で再配分
            yearly_pool = df[outflow_count_col].sum()
            inflow_count_col = f'inflow_count_{year}'
            df[inflow_count_col] = df[StandardColumns.DISTRIBUTION_RATE] * yearly_pool
        
        return df


class RedistributionCalculator:
    """人口増減に基づく再配分計算を行うクラス"""

    @staticmethod
    def apply_weighted_redistribution(
        df: pd.DataFrame,
        flow_col: str,
        rate: float,
        population_diff_col: str = StandardColumns.POPULATION_CHANGE_DIFF
    ) -> pd.DataFrame:
        """
        人口増減を考慮した重み付き再配分を適用
        
        Args:
            df: 流入人口と人口増減差分を含むデータフレーム
            flow_col: 流入人口カラム名（データソース固有のカラム名）
            rate: 再配分率
            population_diff_col: 人口増減差分カラム名（デフォルト: population_change_diff）
        
        Returns:
            再配分後の流入人口が追加されたデータフレーム
        """
        df = df.copy()
        
        if population_diff_col not in df.columns:
            raise ValueError(
                f"人口増減差分カラム '{population_diff_col}' が見つかりません。"
                f"利用可能なカラム: {list(df.columns)[:20]}"
            )
        
        if flow_col not in df.columns:
            raise ValueError(
                f"流入人口カラム '{flow_col}' が見つかりません。"
                f"利用可能なカラム: {list(df.columns)[:20]}"
            )
        
        mask_neg = df[population_diff_col] < 0
        contribution = (
            df.loc[mask_neg, population_diff_col].abs() * rate
        ).clip(upper=df.loc[mask_neg, flow_col])
        df.loc[mask_neg, 'pool_contribution'] = contribution
        
        mask_pos = df[population_diff_col] > 0
        total_diff_pos = df.loc[mask_pos, population_diff_col].sum()
        df['dist_ratio'] = 0.0
        if total_diff_pos > 0:
            df.loc[mask_pos, 'dist_ratio'] = (
                df.loc[mask_pos, population_diff_col] / total_diff_pos
            )
        
        total_pool = df['pool_contribution'].sum()
        df[f'{flow_col}_人口増減調整'] = (
            df[flow_col] - df['pool_contribution'].fillna(0) + (df['dist_ratio'] * total_pool)
        )
        return df.drop(columns=['pool_contribution', 'dist_ratio'])
