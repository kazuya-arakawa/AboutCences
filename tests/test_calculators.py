"""calculatorsモジュールのテスト"""
import pandas as pd
import numpy as np
import pytest

from src.domain.calculators import FlowRateCalculator, RedistributionCalculator


class TestFlowRateCalculator:
    """FlowRateCalculatorのテストクラス"""

    def test_calculate_flow_rates(self):
        """転出率と分配率の計算テスト"""
        # ダミーデータの作成
        data = {
            '市区町村名': ['市A', '市B', '市C'],
            '転出者': [100, 200, 150],
            '常住者': [10000, 20000, 15000],
            '国内からの転入者': [50, 100, 75]
        }
        df = pd.DataFrame(data)

        # 計算実行
        result = FlowRateCalculator.calculate_flow_rates(df)

        # 検証
        assert '転出率' in result.columns
        assert '分配率' in result.columns

        # 転出率の検証（転出者/常住者）
        expected_outflow_rate_a = 100 / 10000  # 0.01
        expected_outflow_rate_b = 200 / 20000  # 0.01
        expected_outflow_rate_c = 150 / 15000  # 0.01
        assert abs(result.loc[0, '転出率'] - expected_outflow_rate_a) < 1e-10
        assert abs(result.loc[1, '転出率'] - expected_outflow_rate_b) < 1e-10
        assert abs(result.loc[2, '転出率'] - expected_outflow_rate_c) < 1e-10

        # 分配率の検証（国内からの転入者 / 総転入者）
        total_inflow = 50 + 100 + 75  # 225
        expected_distribution_rate_a = 50 / total_inflow
        expected_distribution_rate_b = 100 / total_inflow
        expected_distribution_rate_c = 75 / total_inflow
        assert abs(result.loc[0, '分配率'] - expected_distribution_rate_a) < 1e-10
        assert abs(result.loc[1, '分配率'] - expected_distribution_rate_b) < 1e-10
        assert abs(result.loc[2, '分配率'] - expected_distribution_rate_c) < 1e-10

        # 元のデータが変更されていないことを確認
        assert '転出率' not in df.columns
        assert '分配率' not in df.columns

    def test_calculate_flow_rates_with_zero_population(self):
        """常住者が0の場合のテスト（NaNが返されることを確認）"""
        data = {
            '市区町村名': ['市A', '市B'],
            '転出者': [100, 200],
            '常住者': [0, 20000],
            '国内からの転入者': [50, 100]
        }
        df = pd.DataFrame(data)

        result = FlowRateCalculator.calculate_flow_rates(df)

        # 常住者が0の場合は転出率がNaNになる
        assert pd.isna(result.loc[0, '転出率'])
        assert not pd.isna(result.loc[1, '転出率'])

    def test_calculate_influence_rate(self):
        """駅距離に基づく影響率の計算テスト"""
        # ダミーデータの作成
        data = {
            '市区町村名': ['市A', '市A', '市B', '市B'],
            '距離_main': [500, 1500, 800, 2000]
        }
        df = pd.DataFrame(data)
        threshold = 2000.0

        # 計算実行
        result = FlowRateCalculator.calculate_influence_rate(
            df, dist_col='距離_main', suffix='main', threshold=threshold
        )

        # 検証
        assert f'駅距離分配率_main' in result.columns
        assert 'score_main' not in result.columns  # 中間カラムが削除されていることを確認

        # スコアの計算確認（1 - 距離/閾値、ただし0以上）
        # 市A: 500 -> 1 - 500/2000 = 0.75, 1500 -> 1 - 1500/2000 = 0.25
        # 市B: 800 -> 1 - 800/2000 = 0.6, 2000 -> 1 - 2000/2000 = 0.0

        # 分配率の合計が各市区町村で1になることを確認
        group_a = result[result['市区町村名'] == '市A']
        group_b = result[result['市区町村名'] == '市B']
        assert abs(group_a['駅距離分配率_main'].sum() - 1.0) < 1e-10
        assert abs(group_b['駅距離分配率_main'].sum() - 1.0) < 1e-10

    def test_calculate_influence_rate_with_distance_over_threshold(self):
        """閾値を超える距離の場合のテスト（スコアが0になることを確認）"""
        data = {
            '市区町村名': ['市A', '市A'],
            '距離_main': [2500, 3000]  # 閾値2000を超える
        }
        df = pd.DataFrame(data)
        threshold = 2000.0

        result = FlowRateCalculator.calculate_influence_rate(
            df, dist_col='距離_main', suffix='main', threshold=threshold
        )

        # 閾値を超える距離の場合、スコアは0になる
        assert all(result['駅距離分配率_main'] == 0)

    def test_calculate_future_inflow_by_year(self):
        """将来流入人口の計算テスト"""
        # ダミーデータの作成
        data = {
            '市区町村名': ['市A', '市B', '市C'],
            '転出率': [0.01, 0.02, 0.015],
            '分配率': [0.2, 0.3, 0.5],
            '2025年': [10000, 20000, 15000],
            '2030年': [9500, 21000, 16000]
        }
        df = pd.DataFrame(data)
        years = [2025, 2030]

        # 計算実行
        result = FlowRateCalculator.calculate_future_inflow_by_year(df, years)

        # 検証
        for year in years:
            col_year = f'{year}年'
            outflow_col = f'転出数_{col_year}'
            inflow_col = f'転入数_{col_year}'

            assert outflow_col in result.columns
            assert inflow_col in result.columns

            # 転出数の検証（転出率 × その年の人口）
            if year == 2025:
                expected_pop_a = 10000
            else:  # 2030年
                expected_pop_a = 9500
            
            expected_outflow_a = 0.01 * expected_pop_a
            assert abs(result.loc[0, outflow_col] - expected_outflow_a) < 1e-5

            # 転入数の検証（分配率 × 総転出数プール）
            if year == 2025:
                total_pool = (0.01 * 10000) + (0.02 * 20000) + (0.015 * 15000)  # 100 + 400 + 225 = 725
                expected_inflow_a = 0.2 * total_pool  # 145
            else:  # 2030年
                total_pool = (0.01 * 9500) + (0.02 * 21000) + (0.015 * 16000)  # 95 + 420 + 240 = 755
                expected_inflow_a = 0.2 * total_pool  # 151
            assert abs(result.loc[0, inflow_col] - expected_inflow_a) < 1e-5


class TestRedistributionCalculator:
    """RedistributionCalculatorのテストクラス"""

    def test_apply_weighted_redistribution(self):
        """重み付き再配分のテスト"""
        # ダミーデータの作成
        data = {
            '市区町村名': ['市A', '市B', '市C', '市D'],
            '転入数_2025年': [100, 200, 150, 120],
            'R22_R2差分': [-50, 100, -30, 80]  # 負の値: 人口減少、正の値: 人口増加
        }
        df = pd.DataFrame(data)
        rate = 0.5

        # 計算実行
        result = RedistributionCalculator.apply_weighted_redistribution(
            df, flow_col='転入数_2025年', rate=rate
        )

        # 検証
        assert f'転入数_2025年_人口増減調整' in result.columns
        assert 'pool_contribution' not in result.columns  # 中間カラムが削除されていることを確認
        assert 'dist_ratio' not in result.columns

        # 基本的な挙動の確認
        # 負の値（人口減少）の市区町村からプールへの貢献
        # 市A: min(|-50| * 0.5, 100) = min(25, 100) = 25
        # 市C: min(|-30| * 0.5, 150) = min(15, 150) = 15
        # 総プール: 25 + 15 = 40

        # 正の値（人口増加）の市区町村への分配比率
        # 市B: 100 / (100 + 80) = 100/180 ≈ 0.5556
        # 市D: 80 / (100 + 80) = 80/180 ≈ 0.4444

        # 市Aの調整後: 100 - 25 + (0 * 40) = 75
        # 市Bの調整後: 200 - 0 + (100/180 * 40) ≈ 200 + 22.22 ≈ 222.22
        # 市Cの調整後: 150 - 15 + (0 * 40) = 135
        # 市Dの調整後: 120 - 0 + (80/180 * 40) ≈ 120 + 17.78 ≈ 137.78

        # 実際の値を確認
        result_col = '転入数_2025年_人口増減調整'
        assert result.loc[0, result_col] == 75.0  # 市A
        assert result.loc[2, result_col] == 135.0  # 市C
        # 市Bと市Dは分配があるので近似で確認
        assert abs(result.loc[1, result_col] - 222.222) < 1.0
        assert abs(result.loc[3, result_col] - 137.778) < 1.0

    def test_apply_weighted_redistribution_no_positive_diff(self):
        """人口増加がない場合のテスト"""
        data = {
            '市区町村名': ['市A', '市B'],
            '転入数_2025年': [100, 200],
            'R22_R2差分': [-50, -30]  # すべて負の値
        }
        df = pd.DataFrame(data)
        rate = 0.5

        result = RedistributionCalculator.apply_weighted_redistribution(
            df, flow_col='転入数_2025年', rate=rate
        )

        result_col = '転入数_2025年_人口増減調整'
        # 人口増加がない場合、プールからの分配は0
        # 市A: 100 - 25 = 75
        # 市B: 200 - 15 = 185
        assert result.loc[0, result_col] == 75.0
        assert result.loc[1, result_col] == 185.0

    def test_apply_weighted_redistribution_contribution_clipping(self):
        """プールへの貢献が転入数を超えないことを確認（クリッピングのテスト）"""
        data = {
            '市区町村名': ['市A'],
            '転入数_2025年': [20],  # 小さな転入数
            'R22_R2差分': [-100]  # 大きな負の値
        }
        df = pd.DataFrame(data)
        rate = 0.5

        result = RedistributionCalculator.apply_weighted_redistribution(
            df, flow_col='転入数_2025年', rate=rate
        )

        result_col = '転入数_2025年_人口増減調整'
        # 貢献は min(|-100| * 0.5, 20) = min(50, 20) = 20 にクリップされる
        # 調整後: 20 - 20 = 0
        assert result.loc[0, result_col] == 0.0


if __name__ == '__main__':
    # テストの実行と詳細な出力
    pytest.main([__file__, '-v', '--tb=short'])