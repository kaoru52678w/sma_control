#!/usr/bin/env python3

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import sys
import os
from datetime import datetime

class CSVMovementAnalyzerNoVelocity:
    def __init__(self, csv_path):
        self.csv_path = csv_path
        self.df = None
        self.load_csv()
    
    def load_csv(self):
        try:
            self.df = pd.read_csv(self.csv_path)
            print(f"CSV読み込み完了: {len(self.df)}行")
            print(f"列: {list(self.df.columns)}")
        except Exception as e:
            print(f"CSV読み込みエラー: {e}")
            return False
        return True
    
    def calculate_movement_distance(self):
        if self.df is None:
            return False
        
        self.df['movement_distance'] = 0.0
        self.df['cumulative_distance'] = 0.0
        
        last_x, last_y = None, None
        cumulative_dist = 0.0
        
        for i in range(len(self.df)):
            row = self.df.iloc[i]
            
            if pd.notna(row.get('marker_x')) and pd.notna(row.get('marker_y')):
                current_x = row['marker_x']
                current_y = row['marker_y']
                
                if last_x is not None and last_y is not None:
                    distance = np.sqrt((current_x - last_x)**2 + (current_y - last_y)**2)
                    self.df.at[i, 'movement_distance'] = distance
                    cumulative_dist += distance
                    self.df.at[i, 'cumulative_distance'] = cumulative_dist
                
                last_x, last_y = current_x, current_y
            else:
                last_x, last_y = None, None
        
        print(f"移動距離計算完了:")
        print(f"  最大移動距離: {self.df['movement_distance'].max():.2f} pixels")
        print(f"  平均移動距離: {self.df['movement_distance'].mean():.2f} pixels")
        print(f"  総移動距離: {self.df['cumulative_distance'].max():.2f} pixels")
        
        return True
    
    def create_correlation_graph(self, output_dir=None, pwm_freq=1.0, pwm_duty=0.05):
        if self.df is None:
            return False
        
        if output_dir is None:
            output_dir = os.path.dirname(self.csv_path)
        
        if 'frame' in self.df.columns:
            frame_data = self.df['frame']
            time_label = 'Frame Number (Video Sync)'
        else:
            frame_data = self.df.index
            time_label = 'Frame Index'
        
        fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(15, 8), sharex=True)
        
        pwm_impulse = np.zeros(len(self.df))
        
        if 'manual_pwm_on' in self.df.columns:
            pwm_on_data = self.df['manual_pwm_on'].astype(bool)
            
            fps = 30.0
            pwm_period_frames = fps / pwm_freq
            pwm_on_frames = pwm_period_frames * pwm_duty
            
            for i in range(len(self.df)):
                if pwm_on_data.iloc[i]:
                    cycle_position = (frame_data.iloc[i] % pwm_period_frames) if pwm_period_frames > 0 else 0
                    if cycle_position < pwm_on_frames:
                        pwm_impulse[i] = 1.0
        
        ax1.fill_between(frame_data, pwm_impulse, alpha=0.3, color='red', label=f'PWM Impulse ({pwm_freq}Hz, {pwm_duty*100}% duty)')
        ax1.plot(frame_data, pwm_impulse, color='red', linewidth=1)
        
        if 'manual_pwm_on' in self.df.columns:
            pwm_background = self.df['manual_pwm_on'].astype(float) * 0.1
            ax1.fill_between(frame_data, pwm_background, alpha=0.2, color='orange', label='Arduino ON Period')
        
        ax1.set_ylabel('PWM Signal')
        ax1.set_title(f'Arduino PWM Impulse vs Marker Movement ({pwm_freq}Hz, {pwm_duty*100}% Duty, 30fps)')
        ax1.grid(True, alpha=0.3)
        ax1.legend()
        ax1.set_ylim(-0.1, 1.2)
        
        movement_data = self.df['movement_distance']
        ax2.plot(frame_data, movement_data, color='blue', alpha=0.7, linewidth=1, label='Movement Distance')
        ax2.fill_between(frame_data, movement_data, alpha=0.2, color='blue')
        ax2.set_ylabel('Movement Distance (pixels)')
        ax2.set_xlabel(time_label)
        ax2.grid(True, alpha=0.3)
        ax2.legend()
        
        plt.tight_layout()
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_path = f"{output_dir}/movement_correlation_no_velocity_{timestamp}.png"
        plt.savefig(output_path, dpi=300, bbox_inches='tight')
        plt.close()
        
        print(f"相関グラフ保存: {output_path}")
        
        self.calculate_correlation_stats()
        
        return output_path
    
    def calculate_correlation_stats(self):
        if self.df is None:
            return
        
        arduino_col = 'manual_pwm_on' if 'manual_pwm_on' in self.df.columns else 'pwm_actual'
        
        if arduino_col in self.df.columns:
            on_movements = self.df[self.df[arduino_col] == True]['movement_distance']
            off_movements = self.df[self.df[arduino_col] == False]['movement_distance']
            
            print(f"\n=== 移動-Arduino相関統計 ===")
            print(f"Arduino ON時の移動:")
            print(f"  平均移動距離: {on_movements.mean():.2f} pixels")
            print(f"  最大移動距離: {on_movements.max():.2f} pixels")
            print(f"  移動データ数: {len(on_movements)}")
            
            print(f"Arduino OFF時の移動:")
            print(f"  平均移動距離: {off_movements.mean():.2f} pixels")
            print(f"  最大移動距離: {off_movements.max():.2f} pixels")
            print(f"  移動データ数: {len(off_movements)}")
            
            if len(on_movements) > 0 and len(off_movements) > 0:
                ratio = on_movements.mean() / off_movements.mean()
                print(f"移動比率 (ON/OFF): {ratio:.2f}x")
                
                from scipy import stats
                try:
                    t_stat, p_value = stats.ttest_ind(on_movements, off_movements)
                    print(f"t-test p-value: {p_value:.6f}")
                    if p_value < 0.05:
                        print("統計的に有意な差があります (p < 0.05)")
                    else:
                        print("統計的有意差なし (p >= 0.05)")
                except:
                    print("統計テストを実行できませんでした")
    
    def save_enhanced_csv(self, output_path=None):
        if self.df is None:
            return False
        
        if output_path is None:
            base_name = os.path.splitext(self.csv_path)[0]
            output_path = f"{base_name}_with_movement_no_velocity.csv"
        
        try:
            self.df.to_csv(output_path, index=False)
            print(f"拡張CSVファイル保存: {output_path}")
            return output_path
        except Exception as e:
            print(f"CSV保存エラー: {e}")
            return False
    
    def process(self, create_graph=True, save_csv=True, pwm_freq=1.0, pwm_duty=0.05):
        if not self.df is not None:
            return False
        
        print("=== CSV移動解析開始（速度なし版）====")
        print(f"PWM設定: 周波数{pwm_freq}Hz, デューティ比{pwm_duty*100}%")
        
        if not self.calculate_movement_distance():
            print("移動距離計算に失敗")
            return False
        
        if save_csv:
            enhanced_csv = self.save_enhanced_csv()
            if not enhanced_csv:
                return False
        
        if create_graph:
            graph_path = self.create_correlation_graph(pwm_freq=pwm_freq, pwm_duty=pwm_duty)
            if not graph_path:
                return False
        
        print("=== CSV移動解析完了（速度なし版）====")
        return True

def main():
    if len(sys.argv) < 2:
        print("使用方法: python3 csv_movement_analyzer_no_velocity.py <csv_file_path> [--no-graph] [--no-save] [--freq=1.0] [--duty=0.05]")
        print("例: python3 csv_movement_analyzer_no_velocity.py ./output/20250903_224704/sync_log_20250903_224748.csv")
        print("例: python3 csv_movement_analyzer_no_velocity.py ./output/20250903_224704/sync_log_20250903_224748.csv --freq=1.0 --duty=0.05")
        return
    
    csv_path = sys.argv[1]
    
    create_graph = '--no-graph' not in sys.argv
    save_csv = '--no-save' not in sys.argv
    
    pwm_freq = 1.0
    pwm_duty = 0.05
    
    for arg in sys.argv[2:]:
        if arg.startswith('--freq='):
            pwm_freq = float(arg.split('=')[1])
        elif arg.startswith('--duty='):
            pwm_duty = float(arg.split('=')[1])
    
    if not os.path.exists(csv_path):
        print(f"エラー: CSVファイルが見つかりません: {csv_path}")
        return
    
    analyzer = CSVMovementAnalyzerNoVelocity(csv_path)
    
    try:
        success = analyzer.process(create_graph=create_graph, save_csv=save_csv, pwm_freq=pwm_freq, pwm_duty=pwm_duty)
        if success:
            print("✓ 移動解析が完了しました")
        else:
            print("✗ 移動解析に失敗しました")
    except KeyboardInterrupt:
        print("\n処理が中断されました")
    except Exception as e:
        print(f"エラー: {e}")

if __name__ == "__main__":
    main()