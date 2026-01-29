from pyomo.environ import *
from jjpc_get_params import get_params, get_product_prices

# --- 1. 数据加载与预处理 ---
unit_params, tank_params, mat_params, _ = get_params()
product_prices = get_product_prices()

# 硫含量继承映射 (确保子流股和储罐流股都有数值)
mat_to_sul = {}
for m_main, m_data in mat_params.items():
    s_val = m_data.get('sul', 0)
    mat_to_sul[m_main] = s_val 
    if 'mat_flows' in m_data:
        for s_sub in m_data['mat_flows']:
            mat_to_sul[s_sub] = s_val

for t_id, t_data in tank_params.items():
    t_sul = t_data.get('sul', 0)
    if 'tank_outflows' in t_data:
        for out_mat in t_data['tank_outflows']:
            mat_to_sul[out_mat] = t_sul

all_mats = set()
for u in unit_params.values(): all_mats.update(u['unit_input'] + u['unit_output'])
for t in tank_params.values(): all_mats.update(t['tank_inflows'] + t['tank_outflows'])
for m_main, m_data in mat_params.items():
    all_mats.add(m_main); all_mats.update(m_data['mat_flows'])

model = ConcreteModel()
model.periods = Set(initialize=['p1', 'p2', 'p3'])
model.units = Set(initialize=list(unit_params.keys()))
model.tanks = Set(initialize=list(tank_params.keys()))
model.mats = Set(initialize=list(all_mats))

# --- 2. 变量定义 ---
model.unit_load = Var(model.periods, model.units, within=NonNegativeReals)
model.mat_value = Var(model.periods, model.mats, within=NonNegativeReals)
model.tank_value = Var(model.periods, model.tanks, within=NonNegativeReals)
model.sul_slack = Var(model.periods, model.units, within=NonNegativeReals)

model.constraints = ConstraintList()

# --- 3. 约束构建 ---
for p in model.periods:
    for u in model.units:
        if u == 'CDU1': model.constraints.add(model.unit_load[p, u] == 13000)
        elif u == 'CDU2': model.constraints.add(model.unit_load[p, u] == 8800)
        else:
            model.constraints.add(model.unit_load[p, u] <= unit_params[u]['rated_load'] * unit_params[u]['max_load_factor'])

        if unit_params[u]['unit_input']:
            model.constraints.add(sum(model.mat_value[p, im] for im in unit_params[u]['unit_input']) == model.unit_load[p, u])
            limit = unit_params[u]['sul_db_limit']
            if limit != -999:
                model.constraints.add(sum(model.mat_value[p, im] * (mat_to_sul.get(im, 0) - limit) 
                                          for im in unit_params[u]['unit_input']) <= model.sul_slack[p, u])

        for i, om in enumerate(unit_params[u]['unit_output']):
            y = unit_params[u]['base_yield'][i]
            model.constraints.add(model.mat_value[p, om] == model.unit_load[p, u] * y * 0.01)

    for m, d in mat_params.items():
        if d.get('mat_flows'):
            model.constraints.add(sum(model.mat_value[p, s] for s in d['mat_flows']) == model.mat_value[p, m_main if 'm_main' in locals() else m])

    for t in model.tanks:
        prev_inv = tank_params[t]['tank_inventory'] if p == 'p1' else model.tank_value[model.periods.prev(p), t]
        model.constraints.add(model.tank_value[p, t] == prev_inv + sum(model.mat_value[p, im] for im in tank_params[t]['tank_inflows']) - sum(model.mat_value[p, om] for om in tank_params[t]['tank_outflows']))
        model.constraints.add(model.tank_value[p, t] <= tank_params[t]['tank_inventory_upper'] * 1.5)

def objective_rule(model):
    revenue = sum(model.mat_value[p, m] * product_prices[m] for p in model.periods for m in product_prices if m in model.mats)
    penalty = sum(model.sul_slack[p, u] * 1e6 for p in model.periods for u in model.units)
    return revenue - penalty

model.obj = Objective(expr=objective_rule, sense=maximize)

# --- 4. 求解 ---
solver = SolverFactory('gams', executable=r'D:\Files\Gams\48\gams.exe')
solver.solve(model, tee=False)

# --- 5. 详细结果打印 ---
print("\n" + "="*80)
print(f"{'装置名称':<12} | {'总负荷':>10} | {'混合硫(%)':>10} | {'进料来源构成 (流股: 流量)'}")
print("-"*80)

for u in model.units:
    ld = value(model.unit_load['p1', u])
    if ld > 0.1:
        # 计算混合硫
        inputs = unit_params[u]['unit_input']
        total_sul = sum(value(model.mat_value['p1', im]) * mat_to_sul.get(im, 0) for im in inputs)
        calc_sul = total_sul / ld if ld > 0 else 0
        
        # 提取详细进料来源
        feed_details = []
        for im in inputs:
            val = value(model.mat_value['p1', im])
            if val > 0.1:
                feed_details.append(f"{im}: {val:.1f}")
        
        feed_str = ", ".join(feed_details)
        print(f"{u:<12} | {ld:>10.2f} | {calc_sul:>9.4f}% | {feed_str}")

print("="*80)