from pyomo.environ import *
from jjpc_get_params import get_params, get_product_prices
import json


# --- 配置 ---
period_num = 3
crude_price = 4500.0  
unit_cost_rate = 60.0 
tank_storage_cost_rate = 5.0  # 新增：储罐库存持有成本 (元/吨/周期)
# --- 数据加载 ---
unit_params, tank_params, mat_params, _ = get_params()
product_prices = get_product_prices()

# --- 动态物料集合构建 (防错增强版) ---
all_mats = set()
# 1. 装置的所有进料和出料
for u_data in unit_params.values():
    all_mats.update(u_data['unit_input'])
    all_mats.update(u_data['unit_output'])
# 2. 罐区的所有进料和出料
for t_data in tank_params.values():
    all_mats.update(t_data['tank_inflows'])
    all_mats.update(t_data['tank_outflows'])
# 3. 分流表中的所有主物料和子物料
for m_main, m_data in mat_params.items():
    all_mats.add(m_main)
    all_mats.update(m_data['mat_flows'])

# 调试打印：确认 GW2COK1 是否在集合中
print(f"DEBUG: 物料集合总数 {len(all_mats)}")
if 'GW2COK1' in all_mats:
    print("DEBUG: ✅ 已识别 GW2COK1")
else:
    print("DEBUG: ❌ 仍未识别 GW2COK1，请核查 SQL 拼写")

model = ConcreteModel()
model.periods = Set(initialize=['p' + str(i) for i in range(1, period_num + 1)])
model.units = Set(initialize=list(unit_params.keys()))
model.tanks = Set(initialize=list(tank_params.keys()))
model.mats = Set(initialize=list(all_mats))

# --- 变量 ---
model.unit_load = Var(model.periods, model.units, within=NonNegativeReals, bounds=(0, 2e5))
model.mat_value = Var(model.periods, model.mats, within=NonNegativeReals, bounds=(0, 2e5))
model.tank_value = Var(model.periods, model.tanks, within=NonNegativeReals, bounds=(0, 1e6))
model.unit_sul_value = Var(model.periods, model.units, within=NonNegativeReals, bounds=(0, 100))
model.mat_sul_value = Var(model.periods, model.mats, within=NonNegativeReals, bounds=(0, 100))

model.constraints = ConstraintList()

for p in model.periods:
    # 装置约束
    for u in model.units:
        if u == 'CDU1':
            # 设定 1常 固定进料量为 13000
            model.constraints.add(model.unit_load[p, u] == 13000)
        elif u == 'CDU2':
            # 设定 2常 固定进料量为 8800
            model.constraints.add(model.unit_load[p, u] == 8800)
        else:
            model.constraints.add(model.unit_load[p, u] >= unit_params[u]['rated_load'] * unit_params[u]['min_load_factor'])
            model.constraints.add(model.unit_load[p, u] <= unit_params[u]['rated_load'] * unit_params[u]['max_load_factor'])
            if u not in ['CDU1', 'CDU2'] and unit_params[u]['unit_input']:
                model.constraints.add(sum(model.mat_value[p, im] for im in unit_params[u]['unit_input']) == model.unit_load[p, u])
            for i, om in enumerate(unit_params[u]['unit_output']):
                y = unit_params[u]['base_yield'][i]
                model.constraints.add(model.mat_value[p, om] == model.unit_load[p, u] * y * 0.01)
            if unit_params[u]['sul_db_limit'] != -999:
                model.constraints.add(model.unit_sul_value[p, u] <= unit_params[u]['sul_db_limit'])

    # 分流约束
    for m in mat_params.keys():
        subs = mat_params[m]['mat_flows']
        if subs:
            model.constraints.add(sum(model.mat_value[p, s] for s in subs) == model.mat_value[p, m])
            for s in subs:
                model.constraints.add(model.mat_sul_value[p, s] == model.mat_sul_value[p, m])

    # 储罐约束
    for t in model.tanks:
        prev_inv = tank_params[t]['tank_inventory'] if p == 'p1' else model.tank_value[model.periods.prev(p), t]
        model.constraints.add(model.tank_value[p, t] == prev_inv + 
                              sum(model.mat_value[p, im] for im in tank_params[t]['tank_inflows']) - 
                              sum(model.mat_value[p, om] for om in tank_params[t]['tank_outflows']))
        model.constraints.add(model.tank_value[p, t] >= tank_params[t]['tank_inventory_lower'])
        model.constraints.add(model.tank_value[p, t] <= tank_params[t]['tank_inventory_upper'])

# 目标：利润最大化
def objective_rule(model):
    revenue = sum(model.mat_value[p, m] * product_prices[m] for p in model.periods for m in product_prices if m in model.mats)
    crude = sum((model.unit_load[p, 'CDU1'] + model.unit_load[p, 'CDU2']) * crude_price for p in model.periods)
    op = sum(model.unit_load[p, u] * unit_cost_rate for p in model.periods for u in model.units)
    storage_cost = sum(model.tank_value[p, t] * tank_storage_cost_rate 
                       for p in model.periods for t in model.tanks)
    return revenue  - op - storage_cost

model.obj = Objective(expr=objective_rule, sense=maximize)

# 在创建 SolverFactory 时就锁定 GAMS 的位置
solver = SolverFactory('gams', executable=r'D:\Files\Gams\48\gams.exe')

# 调用时只需指定子求解器 antigone
results = solver.solve(model, tee=True, solver='cplex')

if results.solver.termination_condition == TerminationCondition.optimal:
    print(f"\n" + "="*50)
    print(f"✅ 优化成功！总利润: {value(model.obj):,.2f} 元")
    print("="*50)

    # 1. 打印各装置负荷
    print("\n[ 各装置负荷 (Unit Load) ]")
    print(f"{'装置名称':<15} {'周期1':>12} {'周期2':>12} {'周期3':>12}")
    for u in model.units:
        loads = [value(model.unit_load[p, u]) for p in model.periods]
        print(f"{u:<15} {loads[0]:>12.2f} {loads[1]:>12.2f} {loads[2]:>12.2f}")

    # 2. 打印产品产量 (仅打印有价格且产量不为0的产品)
    print("\n[ 主要产品产量 (Product Output) ]")
    print(f"{'产品来源':<20} {'周期1':>12} {'周期2':>12} {'周期3':>12} {'单价':>10}")
    for m in product_prices.keys():
        if m in model.mats:
            outputs = [value(model.mat_value[p, m]) for p in model.periods]
            # 只有当至少有一个周期的产量大于 0.1 时才打印，避免屏幕被零值刷屏
            if any(val > 0.1 for val in outputs):
                price = product_prices[m]
                print(f"{m:<20} {outputs[0]:>12.2f} {outputs[1]:>12.2f} {outputs[2]:>12.2f} {price:>10.0f}")

    # 3. 经济汇总
    total_rev = sum(value(model.mat_value[p, m]) * product_prices[m] 
                    for p in model.periods for m in product_prices if m in model.mats)
    total_crude = sum((value(model.unit_load[p, 'CDU1']) + value(model.unit_load[p, 'CDU2'])) * crude_price 
                      for p in model.periods)
    total_op = sum(value(model.unit_load[p, u]) * unit_cost_rate 
                   for p in model.periods for u in model.units)

    total_storage_cost = sum(value(model.tank_value[p, t]) * tank_storage_cost_rate 
                       for p in model.periods for t in model.tanks)
    
    print("\n" + "="*50)
    print(f"总收入:   {total_rev:>18,.2f}")
    print(f"原油成本: -{total_crude:>18,.2f}")
    print(f"加工费:   -{total_op:>18,.2f}")
    print(f"储罐成本: -{total_storage_cost:>18,.2f}")
    print(f"净利润:   {total_rev  - total_op - total_storage_cost -total_storage_cost :>18,.2f}")
    print("="*50)
    # 4. 打印储罐库存状态
    print("\n[ 储罐库存状态 (Tank Inventory) ]")
    print(f"{'储罐名称':<15} {'初始库存':>12} {'周期1':>12} {'周期2':>12} {'周期3':>12} {'安全上限':>12}")
    for t in model.tanks:
        # 获取 SQL 中定义的初始库存和上限
        init_inv = tank_params[t]['tank_inventory']
        upper_limit = tank_params[t]['tank_inventory_upper']
        
        # 获取模型计算出的各周期末库存
        invs = [value(model.tank_value[p, t]) for p in model.periods]
        
        # 为了方便观察，只有当库存在变动，或者库存不为 0 时才打印
        if init_inv > 0.1 or any(v > 0.1 for v in invs):
            print(f"{t:<15} {init_inv:>12.2f} {invs[0]:>12.2f} {invs[1]:>12.2f} {invs[2]:>12.2f} {upper_limit:>12.2f}")

    # 5. 特殊检查：进出平衡诊断 (针对那些库存发生剧烈变化的罐)
    print("\n[ 储罐异动分析 ]")
    for t in model.tanks:
        v1 = value(model.tank_value['p1', t])
        v0 = tank_params[t]['tank_inventory']
        change = v1 - v0
        if abs(change) > 1.0:
            direction = "↑ 增加" if change > 0 else "↓ 减少"
            print(f"储罐 {t:3}: p1周期 {direction} {abs(change):>10.2f} 吨")

else:
    print("❌ 求解未成功，无法打印结果。")

