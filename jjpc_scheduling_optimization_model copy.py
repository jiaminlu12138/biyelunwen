# -*- coding: utf-8 -*-
# @Time : 2025/6/5 下午12:15
# @Author : hanoch
# @File : jjpc_scheduling_optimization_model.py
# @Project : RefineryUS
from pyomo.environ import *
from jjpc_get_params import get_params, get_all_mats, get_cdu_info, get_cdu_input
import json

period_num = 3
load_change_scale = 0.05
cdu1_yield, cdu2_yield = get_cdu_info('wbal')
cdu1_sul, cdu2_sul = get_cdu_info('sul')
cdu1_con, cdu2_con = get_cdu_info('con')
cdu1_spg, cdu2_spg = get_cdu_info('spg')
oil_list = list(cdu1_yield.keys())
cdu1_input, cdu1_input_ratio = get_cdu_input(period_num, oil_list, 11500, 1)
cdu2_input, cdu2_input_ratio = get_cdu_input(period_num, oil_list, 7500, 111)
mat_sets, tank_in, tank_out = get_all_mats()
unit_params, tank_params, mat_params, hydrogen_balance = get_params()
unit_sets = list(unit_params.keys())
tank_sets = list(tank_params.keys())
comp_tank = ['GA1', 'GC4', 'GHO', 'GRF', 'GRO', 'GSF', 'GSO', 'GV1', 'GVR', 'GW1', 'GW2']
# 创建模型
model = ConcreteModel()
# 定义集合
model.units = Set(initialize=unit_sets)
model.tanks = Set(initialize=tank_sets)
model.mats = Set(initialize=mat_sets)
model.tank_out = Set(initialize=tank_out)
model.periods = Set(initialize=['p' + str(i) for i in range(1, period_num + 1)])

# 定义变量
model.unit_load = Var(model.periods, model.units, within=NonNegativeReals, initialize={(p, u): 0.0 for p in model.periods for u in model.units}, bounds=(0, 2e4))
model.unit_sul_value = Var(model.periods, model.units, within=NonNegativeReals, initialize={(p, u): 0.0 for p in model.periods for u in model.units}, bounds=(0, 100))
model.unit_con_value = Var(model.periods, model.units, within=NonNegativeReals, initialize={(p, u): 0.0 for p in model.periods for u in model.units}, bounds=(0, 100))
model.unit_spg_value = Var(model.periods, model.units, within=NonNegativeReals, initialize={(p, u): 0.0 for p in model.periods for u in model.units}, bounds=(0, 2))
model.mat_value = Var(model.periods, model.mats, within=NonNegativeReals, initialize={(p, m): 0.0 for p in model.periods for m in model.mats}, bounds=(0, 2e4))
model.mat_sul_value = Var(model.periods, model.mats, within=NonNegativeReals, initialize={(p, m): 0.0 for p in model.periods for m in model.mats}, bounds=(0, 100))
model.mat_con_value = Var(model.periods, model.mats, within=NonNegativeReals, initialize={(p, m): 0.0 for p in model.periods for m in model.mats}, bounds=(0, 100))
model.mat_spg_value = Var(model.periods, model.mats, within=NonNegativeReals, initialize={(p, m): 0.0 for p in model.periods for m in model.mats}, bounds=(0, 2))
model.tank_value = Var(model.periods, model.tanks, within=NonNegativeReals, initialize={(p, t): 0.0 for p in model.periods for t in model.tanks}, bounds=(0, 1e6))
model.tank_sul_value = Var(model.periods, model.tanks, within=NonNegativeReals, initialize={(p, t): 0.0 for p in model.periods for t in model.tanks}, bounds=(0, 100))
model.tank_con_value = Var(model.periods, model.tanks, within=NonNegativeReals, initialize={(p, t): 0.0 for p in model.periods for t in model.tanks}, bounds=(0, 100))
model.tank_spg_value = Var(model.periods, model.tanks, within=NonNegativeReals, initialize={(p, t): 0.0 for p in model.periods for t in model.tanks}, bounds=(0, 2))
model.spx0_mode = Var(model.periods, within=Binary, initialize={p: 0 for p in model.periods})
model.cdu1_AI_A1_cut_temp = Var(model.periods, within=NonNegativeReals, initialize={p: 155 for p in model.periods}, bounds=(149, 165))
model.cdu1_A1_A2_cut_temp = Var(model.periods, within=NonNegativeReals, initialize={p: 210 for p in model.periods}, bounds=(201, 216))
model.cdu1_V1_V2_cut_temp = Var(model.periods, within=NonNegativeReals, initialize={p: 352 for p in model.periods}, bounds=(344, 359))
model.cdu1_V4_VR_cut_temp = Var(model.periods, within=NonNegativeReals, initialize={p: 562 for p in model.periods}, bounds=(555, 567))
model.cdu2_AI_A1_cut_temp = Var(model.periods, within=NonNegativeReals, initialize={p: 155 for p in model.periods}, bounds=(149, 165))
model.cdu2_A1_A2_cut_temp = Var(model.periods, within=NonNegativeReals, initialize={p: 210 for p in model.periods}, bounds=(201, 216))
model.cdu2_V1_V2_cut_temp = Var(model.periods, within=NonNegativeReals, initialize={p: 352 for p in model.periods}, bounds=(344, 359))
model.cdu2_V3_VR_cut_temp = Var(model.periods, within=NonNegativeReals, initialize={p: 550 for p in model.periods}, bounds=(545, 555))
# 定义约束
model.constraints = ConstraintList()


for p in model.periods:
    # 装置负荷约束
    for u in model.units:
        if u not in ['CDU1', 'CDU2', 'MDO1', 'MDO2', 'MWO1', 'MWO2']:
            # model.constraints.add(model.unit_load[p, u] >= unit_params[u]['rated_load'] * 0.9)
            # model.constraints.add(model.unit_load[p, u] <= unit_params[u]['rated_load'] * 1.05)
            model.constraints.add(model.unit_load[p, u] >= unit_params[u]['rated_load'] * (unit_params[u]['min_load_factor'] + 0.2))
            model.constraints.add(model.unit_load[p, u] <= unit_params[u]['rated_load'] * unit_params[u]['max_load_factor'])
            if p == model.periods.first():
                continue
            else:
                prev_p = model.periods.prev(p)
                model.constraints.add(model.unit_load[p, u] - model.unit_load[prev_p, u] <= unit_params[u]['rated_load'] * load_change_scale)
                model.constraints.add(model.unit_load[p, u] - model.unit_load[prev_p, u] >= -unit_params[u]['rated_load'] * load_change_scale)
    # 装置进料平衡
    for u in model.units:
        if u == 'CDU1':
            model.constraints.add(model.unit_load[p, u] == sum(oil_value for oil, oil_value in cdu1_input[int(p[-1]) - 1].items()))
        elif u == 'CDU2':
            model.constraints.add(model.unit_load[p, u] == sum(oil_value for oil, oil_value in cdu2_input[int(p[-1]) - 1].items()))
        else:
            model.constraints.add(sum(model.mat_value[p, im] for im in unit_params[u]['unit_input']) == model.unit_load[p, u])
    # 装置侧线计算
    for u in model.units:
        if u not in ['CDU1', 'CDU2', 'SPX0']:
            for i, om in enumerate(unit_params[u]['unit_output']):
                model.constraints.add(model.mat_value[p, om] == model.unit_load[p, u] * unit_params[u]['base_yield'][i] * 0.01)
        elif u == 'SPX0':
            for i, om in enumerate(unit_params['SPX0']['unit_output']):
                 model.constraints.add(model.mat_value[p, om] == 0.01 * model.unit_load[p, 'SPX0'] * (unit_params['SPX0']['base_yield'][1][i] * model.spx0_mode[p] + unit_params['SPX0']['base_yield'][0][i] * (1 - model.spx0_mode[p])))
    # 流股分流
    for mat in mat_params.keys():
        m_split = mat_params[mat]['mat_flows']
        model.constraints.add(sum(model.mat_value[p, m_s] for m_s in m_split) == model.mat_value[p, mat])
        # 物料分流性质约束
        for m_s in m_split:
            model.constraints.add(model.mat_sul_value[p, m_s] == model.mat_sul_value[p, mat])
            model.constraints.add(model.mat_spg_value[p, m_s] == model.mat_spg_value[p, mat])
            model.constraints.add(model.mat_con_value[p, m_s] == model.mat_con_value[p, mat])
    # 罐供物料性质约束
    for t in model.tanks:
        mats = tank_params[t]['tank_outflows']
        if len(mats):
            for tm in mats:
                if p == model.periods.first():
                    model.constraints.add(model.mat_sul_value[p, tm] == tank_params[t]['sul'])
                    model.constraints.add(model.mat_spg_value[p, tm] == tank_params[t]['spg'])
                    model.constraints.add(model.mat_con_value[p, tm] == tank_params[t]['con'])
                else:
                    prev_p = model.periods.prev(p)
                    model.constraints.add(model.mat_sul_value[p, tm] == model.tank_sul_value[prev_p, t])
                    model.constraints.add(model.mat_spg_value[p, tm] == model.tank_spg_value[prev_p, t])
                    model.constraints.add(model.mat_con_value[p, tm] == model.tank_con_value[prev_p, t])
    # 装置进出料性质约束
    for u in model.units:
        if u not in ['CDU1', 'CDU2']:
            # # 装置进料性质约束
            # if u not in ['MDO1', 'MDO2', 'MWO1', 'MWO2']:
            #     sul_upper = 10
            #     model.constraints.add(model.unit_sul_value[p, u] <= sul_upper)
            # 装置侧线性质计算
            if u in ['MDO1', 'MDO2', 'MWO1', 'MWO2']:
                for om in unit_params[u]['unit_output']:
                    model.constraints.add(model.mat_sul_value[p, om] * model.unit_load[p, u] == sum(model.mat_sul_value[p, im] * model.mat_value[p, im] for im in unit_params[u]['unit_input']))
                    model.constraints.add(model.mat_con_value[p, om] * model.unit_load[p, u] == sum(model.mat_con_value[p, im] * model.mat_value[p, im] for im in unit_params[u]['unit_input']))
                    model.constraints.add(model.mat_spg_value[p, om] * model.unit_load[p, u] == sum(model.mat_spg_value[p, im] * model.mat_value[p, im] for im in unit_params[u]['unit_input']))
            else:
                model.constraints.add(model.unit_sul_value[p, u] * model.unit_load[p, u] == sum(model.mat_sul_value[p, im] * model.mat_value[p, im] for im in unit_params[u]['unit_input']))
                model.constraints.add(model.unit_con_value[p, u] * model.unit_load[p, u] == sum(model.mat_con_value[p, im] * model.mat_value[p, im] for im in unit_params[u]['unit_input']))
                model.constraints.add(model.unit_spg_value[p, u] * model.unit_load[p, u] == sum(model.mat_spg_value[p, im] * model.mat_value[p, im] for im in unit_params[u]['unit_input']))
                for om in unit_params[u]['unit_output']:
                    if om in mat_params.keys():
                        model.constraints.add(model.mat_sul_value[p, om] == mat_params[om]['sul'] * model.unit_sul_value[p, u])
                        model.constraints.add(model.mat_con_value[p, om] == mat_params[om]['con'] * model.unit_con_value[p, u])
                        model.constraints.add(model.mat_spg_value[p, om] == mat_params[om]['spg'] * model.unit_spg_value[p, u])
                        # model.constraints.add(model.mat_sul_value[p, om] == 0 * model.unit_sul_value[p, u])
                        # model.constraints.add(model.mat_con_value[p, om] == 0 * model.unit_con_value[p, u])
                        # model.constraints.add(model.mat_spg_value[p, om] == 0 * model.unit_spg_value[p, u])

    other_mats = [
        "H2THDT1",
        "H2THDT2",
        "H2TNHT1",
        "H2TSH6P",
        "H2TSH7P",
        "H2TSHCP",
        "H2TSHF4",
        "H2TSHF5",
        "H2TSPX0",
        "H2TWLK1",
        'MARSPX0'
    ]
    for m in other_mats:
        if m == 'MARSPX0':
            model.constraints.add(model.mat_sul_value[p, m] == 0)
            model.constraints.add(model.mat_con_value[p, m] == 0.87)
            model.constraints.add(model.mat_spg_value[p, m] == 0)
        else:
            model.constraints.add(model.mat_sul_value[p, m] == 0)
            model.constraints.add(model.mat_con_value[p, m] == 0)
            model.constraints.add(model.mat_spg_value[p, m] == 0)


# CDU1、CDU2侧线约束
for p in model.periods:
    day = int(p[-1]) - 1
    # CDU1产料约束
    model.constraints.add(model.mat_value[p, 'CDU11AI'] == sum(cdu1_yield[oil]['AI'] * oil_value for oil, oil_value in cdu1_input[day].items())
                          + (model.cdu1_AI_A1_cut_temp[p] - 149) / (165 - 149) * sum(cdu1_yield[oil]['AI_A1'] * oil_value for oil, oil_value in cdu1_input[day].items()))
    model.constraints.add(model.mat_value[p, 'CDU11A1'] == sum(cdu1_yield[oil]['A1'] * oil_value for oil, oil_value in cdu1_input[day].items())
                          + (165 - model.cdu1_AI_A1_cut_temp[p]) / (165 - 149) * sum(cdu1_yield[oil]['AI_A1'] * oil_value for oil, oil_value in cdu1_input[day].items())
                          + (model.cdu1_A1_A2_cut_temp[p] - 201) / (216 - 201) * sum(cdu1_yield[oil]['A1_A2'] * oil_value for oil, oil_value in cdu1_input[day].items()))
    model.constraints.add(model.mat_value[p, 'CDU11A2'] == sum(cdu1_yield[oil]['A2'] * oil_value for oil, oil_value in cdu1_input[day].items())
                          + (216 - model.cdu1_A1_A2_cut_temp[p]) / (216 - 201) * sum(cdu1_yield[oil]['A1_A2'] * oil_value for oil, oil_value in cdu1_input[day].items()))
    model.constraints.add(model.mat_value[p, 'CDU11A3'] == sum(cdu1_yield[oil]['A3'] * oil_value for oil, oil_value in cdu1_input[day].items()))
    model.constraints.add(model.mat_value[p, 'CDU11V1'] == sum(cdu1_yield[oil]['V1'] * oil_value for oil, oil_value in cdu1_input[day].items())
                          + (model.cdu1_V1_V2_cut_temp[p] - 344) / (359 - 344) * sum(cdu1_yield[oil]['V1_V2'] * oil_value for oil, oil_value in cdu1_input[day].items()))
    model.constraints.add(model.mat_value[p, 'CDU11V2'] == sum(cdu1_yield[oil]['V2'] * oil_value for oil, oil_value in cdu1_input[day].items())
                          + (359 - model.cdu1_V1_V2_cut_temp[p]) / (359 - 344) * sum(cdu1_yield[oil]['V1_V2'] * oil_value for oil, oil_value in cdu1_input[day].items()))
    model.constraints.add(model.mat_value[p, 'CDU11V3'] == sum(cdu1_yield[oil]['V3'] * oil_value for oil, oil_value in cdu1_input[day].items()))
    model.constraints.add(model.mat_value[p, 'CDU11V4'] == sum(cdu1_yield[oil]['V4'] * oil_value for oil, oil_value in cdu1_input[day].items())
                          + (model.cdu1_V4_VR_cut_temp[p] - 555) / (567 - 555) * sum(cdu1_yield[oil]['V4_VR'] * oil_value for oil, oil_value in cdu1_input[day].items()))
    model.constraints.add(model.mat_value[p, 'CDU11VR'] == sum(cdu1_yield[oil]['VR'] * oil_value for oil, oil_value in cdu1_input[day].items())
                          + (567 - model.cdu1_V4_VR_cut_temp[p]) / (567 - 555) * sum(cdu1_yield[oil]['V4_VR'] * oil_value for oil, oil_value in cdu1_input[day].items()))
    # CDU1侧线硫含量
    model.constraints.add(model.mat_sul_value[p, 'CDU11AI'] * model.mat_value[p, 'CDU11AI'] == sum(cdu1_sul[oil]['AI'] * oil_value for oil, oil_value in cdu1_input[day].items())
                          + (model.cdu1_AI_A1_cut_temp[p] - 149) / (165 - 149) * sum(cdu1_sul[oil]['AI_A1'] * oil_value for oil, oil_value in cdu1_input[day].items()))
    model.constraints.add(model.mat_sul_value[p, 'CDU11A1'] * model.mat_value[p, 'CDU11A1'] == sum(cdu1_sul[oil]['A1'] * oil_value for oil, oil_value in cdu1_input[day].items())
                          + (165 - model.cdu1_AI_A1_cut_temp[p]) / (165 - 149) * sum(cdu1_sul[oil]['AI_A1'] * oil_value for oil, oil_value in cdu1_input[day].items())
                          + (model.cdu1_A1_A2_cut_temp[p] - 201) / (216 - 201) * sum(cdu1_sul[oil]['A1_A2'] * oil_value for oil, oil_value in cdu1_input[day].items()))
    model.constraints.add(model.mat_sul_value[p, 'CDU11A2'] * model.mat_value[p, 'CDU11A2'] == sum(cdu1_sul[oil]['A2'] * oil_value for oil, oil_value in cdu1_input[day].items())
                          + (216 - model.cdu1_A1_A2_cut_temp[p]) / (216 - 201) * sum(cdu1_sul[oil]['A1_A2'] * oil_value for oil, oil_value in cdu1_input[day].items()))
    model.constraints.add(model.mat_sul_value[p, 'CDU11A3'] * model.mat_value[p, 'CDU11A3'] == sum(cdu1_sul[oil]['A3'] * oil_value for oil, oil_value in cdu1_input[day].items()))
    model.constraints.add(model.mat_sul_value[p, 'CDU11V1'] * model.mat_value[p, 'CDU11V1'] == sum(cdu1_sul[oil]['V1'] * oil_value for oil, oil_value in cdu1_input[day].items())
                          + (model.cdu1_V1_V2_cut_temp[p] - 344) / (359 - 344) * sum(cdu1_sul[oil]['V1_V2'] * oil_value for oil, oil_value in cdu1_input[day].items()))
    model.constraints.add(model.mat_sul_value[p, 'CDU11V2'] * model.mat_value[p, 'CDU11V2'] == sum(cdu1_sul[oil]['V2'] * oil_value for oil, oil_value in cdu1_input[day].items())
                          + (359 - model.cdu1_V1_V2_cut_temp[p]) / (359 - 344) * sum(cdu1_sul[oil]['V1_V2'] * oil_value for oil, oil_value in cdu1_input[day].items()))
    model.constraints.add(model.mat_sul_value[p, 'CDU11V3'] * model.mat_value[p, 'CDU11V3'] == sum(cdu1_sul[oil]['V3'] * oil_value for oil, oil_value in cdu1_input[day].items()))
    model.constraints.add(model.mat_sul_value[p, 'CDU11V4'] * model.mat_value[p, 'CDU11V4'] * 10 == sum(cdu1_sul[oil]['V4'] * oil_value for oil, oil_value in cdu1_input[day].items())
                          + (model.cdu1_V4_VR_cut_temp[p] - 555) / (567 - 555) * sum(cdu1_sul[oil]['V4_VR'] * oil_value for oil, oil_value in cdu1_input[day].items()))
    model.constraints.add(model.mat_sul_value[p, 'CDU11VR'] * model.mat_value[p, 'CDU11VR'] == sum(cdu1_sul[oil]['VR'] * oil_value for oil, oil_value in cdu1_input[day].items())
                          + (567 - model.cdu1_V4_VR_cut_temp[p]) / (567 - 555) * sum(cdu1_sul[oil]['V4_VR'] * oil_value for oil, oil_value in cdu1_input[day].items()))
    # CDU1侧线比重
    model.constraints.add(model.mat_spg_value[p, 'CDU11AI'] * model.mat_value[p, 'CDU11AI'] == sum(cdu1_spg[oil]['AI'] * oil_value for oil, oil_value in cdu1_input_ratio[day].items()) * sum(cdu1_yield[oil]['AI'] * oil_value for oil, oil_value in cdu1_input[day].items())
                          + (model.cdu1_AI_A1_cut_temp[p] - 149) / (165 - 149) * sum(cdu1_spg[oil]['AI_A1'] * oil_value for oil, oil_value in cdu1_input_ratio[day].items()) * sum(cdu1_yield[oil]['AI_A1'] * oil_value for oil, oil_value in cdu1_input[day].items()))
    model.constraints.add(model.mat_spg_value[p, 'CDU11A1'] * model.mat_value[p, 'CDU11A1'] == sum(cdu1_spg[oil]['A1'] * oil_value for oil, oil_value in cdu1_input_ratio[day].items()) * sum(cdu1_yield[oil]['A1'] * oil_value for oil, oil_value in cdu1_input[day].items())
                          + (165 - model.cdu1_AI_A1_cut_temp[p]) / (165 - 149) * sum(cdu1_spg[oil]['AI_A1'] * oil_value for oil, oil_value in cdu1_input_ratio[day].items()) * sum(cdu1_yield[oil]['AI_A1'] * oil_value for oil, oil_value in cdu1_input[day].items())
                          + (model.cdu1_A1_A2_cut_temp[p] - 201) / (216 - 201) * sum(cdu1_spg[oil]['A1_A2'] * oil_value for oil, oil_value in cdu1_input_ratio[day].items()) * sum(cdu1_yield[oil]['A1_A2'] * oil_value for oil, oil_value in cdu1_input[day].items()))
    model.constraints.add(model.mat_spg_value[p, 'CDU11A2'] * model.mat_value[p, 'CDU11A2'] == sum(cdu1_spg[oil]['A2'] * oil_value for oil, oil_value in cdu1_input_ratio[day].items()) * sum(cdu1_yield[oil]['A2'] * oil_value for oil, oil_value in cdu1_input[day].items())
                          + (216 - model.cdu1_A1_A2_cut_temp[p]) / (216 - 201) * sum(cdu1_spg[oil]['A1_A2'] * oil_value for oil, oil_value in cdu1_input_ratio[day].items()) * sum(cdu1_yield[oil]['A1_A2'] * oil_value for oil, oil_value in cdu1_input[day].items()))
    model.constraints.add(model.mat_spg_value[p, 'CDU11A3'] * model.mat_value[p, 'CDU11A3'] == sum(cdu1_spg[oil]['A3'] * oil_value for oil, oil_value in cdu1_input_ratio[day].items()) * sum(cdu1_yield[oil]['A3'] * oil_value for oil, oil_value in cdu1_input[day].items()))
    model.constraints.add(model.mat_spg_value[p, 'CDU11V1'] * model.mat_value[p, 'CDU11V1'] == sum(cdu1_spg[oil]['V1'] * oil_value for oil, oil_value in cdu1_input_ratio[day].items()) * sum(cdu1_yield[oil]['V1'] * oil_value for oil, oil_value in cdu1_input[day].items())
                          + (model.cdu1_V1_V2_cut_temp[p] - 344) / (359 - 344) * sum(cdu1_spg[oil]['V1_V2'] * oil_value for oil, oil_value in cdu1_input_ratio[day].items()) * sum(cdu1_yield[oil]['V1_V2'] * oil_value for oil, oil_value in cdu1_input[day].items()))
    model.constraints.add(model.mat_spg_value[p, 'CDU11V2'] * model.mat_value[p, 'CDU11V2'] == sum(cdu1_spg[oil]['V2'] * oil_value for oil, oil_value in cdu1_input_ratio[day].items()) * sum(cdu1_yield[oil]['V2'] * oil_value for oil, oil_value in cdu1_input[day].items())
                          + (359 - model.cdu1_V1_V2_cut_temp[p]) / (359 - 344) * sum(cdu1_spg[oil]['V1_V2'] * oil_value for oil, oil_value in cdu1_input_ratio[day].items()) * sum(cdu1_yield[oil]['V1_V2'] * oil_value for oil, oil_value in cdu1_input[day].items()))
    model.constraints.add(model.mat_spg_value[p, 'CDU11V3'] * model.mat_value[p, 'CDU11V3'] == sum(cdu1_spg[oil]['V3'] * oil_value for oil, oil_value in cdu1_input_ratio[day].items()) * sum(cdu1_yield[oil]['V3'] * oil_value for oil, oil_value in cdu1_input[day].items()))
    model.constraints.add(model.mat_spg_value[p, 'CDU11V4'] * model.mat_value[p, 'CDU11V4'] == sum(cdu1_spg[oil]['V4'] * oil_value for oil, oil_value in cdu1_input_ratio[day].items()) * sum(cdu1_yield[oil]['V4'] * oil_value for oil, oil_value in cdu1_input[day].items())
                          + (model.cdu1_V4_VR_cut_temp[p] - 555) / (567 - 555) * sum(cdu1_spg[oil]['V4_VR'] * oil_value for oil, oil_value in cdu1_input_ratio[day].items()) * sum(cdu1_yield[oil]['V4_VR'] * oil_value for oil, oil_value in cdu1_input[day].items()))
    model.constraints.add(model.mat_spg_value[p, 'CDU11VR'] * model.mat_value[p, 'CDU11VR'] == sum(cdu1_spg[oil]['VR'] * oil_value for oil, oil_value in cdu1_input_ratio[day].items()) * sum(cdu1_yield[oil]['VR'] * oil_value for oil, oil_value in cdu1_input[day].items())
                          + (567 - model.cdu1_V4_VR_cut_temp[p]) / (567 - 555) * sum(cdu1_spg[oil]['V4_VR'] * oil_value for oil, oil_value in cdu1_input_ratio[day].items()) * sum(cdu1_yield[oil]['V4_VR'] * oil_value for oil, oil_value in cdu1_input[day].items()))
    # CDU1侧线硫残碳
    model.constraints.add(model.mat_con_value[p, 'CDU11AI'] == 0)
    model.constraints.add(model.mat_con_value[p, 'CDU11A1'] == 0)
    model.constraints.add(model.mat_con_value[p, 'CDU11A2'] == 0)
    model.constraints.add(model.mat_con_value[p, 'CDU11A3'] == 0)
    model.constraints.add(model.mat_con_value[p, 'CDU11V1'] * model.mat_value[p, 'CDU11V1'] == sum(cdu1_con[oil]['V1'] * oil_value for oil, oil_value in cdu1_input_ratio[day].items()) * sum(cdu1_yield[oil]['V1'] * oil_value for oil, oil_value in cdu1_input[day].items())
                          + (model.cdu1_V1_V2_cut_temp[p] - 344) / (359 - 344) * sum(cdu1_con[oil]['V1_V2'] * oil_value for oil, oil_value in cdu1_input_ratio[day].items()) * sum(cdu1_yield[oil]['V1_V2'] * oil_value for oil, oil_value in cdu1_input[day].items()))
    model.constraints.add(model.mat_con_value[p, 'CDU11V2'] * model.mat_value[p, 'CDU11V2'] == sum(cdu1_con[oil]['V2'] * oil_value for oil, oil_value in cdu1_input_ratio[day].items()) * sum(cdu1_yield[oil]['V2'] * oil_value for oil, oil_value in cdu1_input[day].items())
                          + (359 - model.cdu1_V1_V2_cut_temp[p]) / (359 - 344) * sum(cdu1_con[oil]['V1_V2'] * oil_value for oil, oil_value in cdu1_input_ratio[day].items()) * sum(cdu1_yield[oil]['V1_V2'] * oil_value for oil, oil_value in cdu1_input[day].items()))
    model.constraints.add(model.mat_con_value[p, 'CDU11V3'] * model.mat_value[p, 'CDU11V3'] == sum(cdu1_con[oil]['V3'] * oil_value for oil, oil_value in cdu1_input_ratio[day].items()) * sum(cdu1_yield[oil]['V3'] * oil_value for oil, oil_value in cdu1_input[day].items()))
    model.constraints.add(model.mat_con_value[p, 'CDU11V4'] * model.mat_value[p, 'CDU11V4'] == sum(cdu1_con[oil]['V4'] * oil_value for oil, oil_value in cdu1_input_ratio[day].items()) * sum(cdu1_yield[oil]['V4'] * oil_value for oil, oil_value in cdu1_input[day].items())
                          + (model.cdu1_V4_VR_cut_temp[p] - 555) / (567 - 555) * sum(cdu1_con[oil]['V4_VR'] * oil_value for oil, oil_value in cdu1_input_ratio[day].items()) * sum(cdu1_yield[oil]['V4_VR'] * oil_value for oil, oil_value in cdu1_input[day].items()))
    model.constraints.add(model.mat_con_value[p, 'CDU11VR'] * model.mat_value[p, 'CDU11VR'] == sum(cdu1_con[oil]['VR'] * oil_value for oil, oil_value in cdu1_input_ratio[day].items()) * sum(cdu1_yield[oil]['VR'] * oil_value for oil, oil_value in cdu1_input[day].items())
                          + (567 - model.cdu1_V4_VR_cut_temp[p]) / (567 - 555) * sum(cdu1_con[oil]['V4_VR'] * oil_value for oil, oil_value in cdu1_input_ratio[day].items()) * sum(cdu1_yield[oil]['V4_VR'] * oil_value for oil, oil_value in cdu1_input[day].items()))

    # CDU2产料约束
    model.constraints.add(model.mat_value[p, 'CDU22AI'] == sum(cdu2_yield[oil]['AI'] * oil_value for oil, oil_value in cdu2_input[day].items())
                          + (model.cdu2_AI_A1_cut_temp[p] - 149) / (165 - 149) * sum(cdu2_yield[oil]['AI_A1'] * oil_value for oil, oil_value in cdu2_input[day].items()))
    model.constraints.add(model.mat_value[p, 'CDU22A1'] == sum(cdu2_yield[oil]['A1'] * oil_value for oil, oil_value in cdu2_input[day].items())
                          + (165 - model.cdu2_AI_A1_cut_temp[p]) / (165 - 149) * sum(cdu2_yield[oil]['AI_A1'] * oil_value for oil, oil_value in cdu2_input[day].items())
                          + (model.cdu2_A1_A2_cut_temp[p] - 201) / (216 - 201) * sum(cdu2_yield[oil]['A1_A2'] * oil_value for oil, oil_value in cdu2_input[day].items()))
    model.constraints.add(model.mat_value[p, 'CDU22A2'] == sum(cdu2_yield[oil]['A2'] * oil_value for oil, oil_value in cdu2_input[day].items())
                          + (216 - model.cdu2_A1_A2_cut_temp[p]) / (216 - 201) * sum(cdu2_yield[oil]['A1_A2'] * oil_value for oil, oil_value in cdu2_input[day].items()))
    model.constraints.add(model.mat_value[p, 'CDU22A3'] == sum(cdu2_yield[oil]['A3'] * oil_value for oil, oil_value in cdu2_input[day].items()))
    model.constraints.add(model.mat_value[p, 'CDU22V1'] == sum(cdu2_yield[oil]['V1'] * oil_value for oil, oil_value in cdu2_input[day].items())
                          + (model.cdu2_V1_V2_cut_temp[p] - 344) / (359 - 344) * sum(cdu2_yield[oil]['V1_V2'] * oil_value for oil, oil_value in cdu2_input[day].items()))
    model.constraints.add(model.mat_value[p, 'CDU22V2'] == sum(cdu2_yield[oil]['V2'] * oil_value for oil, oil_value in cdu2_input[day].items())
                          + (359 - model.cdu2_V1_V2_cut_temp[p]) / (359 - 344) * sum(cdu2_yield[oil]['V1_V2'] * oil_value for oil, oil_value in cdu2_input[day].items()))
    model.constraints.add(model.mat_value[p, 'CDU22V3'] == sum(cdu2_yield[oil]['V3'] * oil_value for oil, oil_value in cdu2_input[day].items())
                          + (model.cdu2_V3_VR_cut_temp[p] - 545) / (555 - 545) * sum(cdu2_yield[oil]['V3_VR'] * oil_value for oil, oil_value in cdu2_input[day].items()))
    model.constraints.add(model.mat_value[p, 'CDU22VR'] == sum(cdu2_yield[oil]['VR'] * oil_value for oil, oil_value in cdu2_input[day].items())
                          + (555 - model.cdu2_V3_VR_cut_temp[p]) / (555 - 545) * sum(cdu2_yield[oil]['V3_VR'] * oil_value for oil, oil_value in cdu2_input[day].items()))
    # CDU2侧线硫含量
    model.constraints.add(model.mat_sul_value[p, 'CDU22AI'] * model.mat_value[p, 'CDU22AI'] == sum(cdu2_sul[oil]['AI'] * oil_value for oil, oil_value in cdu2_input[day].items())
                          + (model.cdu2_AI_A1_cut_temp[p] - 149) / (165 - 149) * sum(cdu2_sul[oil]['AI_A1'] * oil_value for oil, oil_value in cdu2_input[day].items()))
    model.constraints.add(model.mat_sul_value[p, 'CDU22A1'] * model.mat_value[p, 'CDU22A1'] == sum(cdu2_sul[oil]['A1'] * oil_value for oil, oil_value in cdu2_input[day].items())
                          + (165 - model.cdu2_AI_A1_cut_temp[p]) / (165 - 149) * sum(cdu2_sul[oil]['AI_A1'] * oil_value for oil, oil_value in cdu2_input[day].items())
                          + (model.cdu2_A1_A2_cut_temp[p] - 201) / (216 - 201) * sum(cdu2_sul[oil]['A1_A2'] * oil_value for oil, oil_value in cdu2_input[day].items()))
    model.constraints.add(model.mat_sul_value[p, 'CDU22A2'] * model.mat_value[p, 'CDU22A2'] == sum(cdu2_sul[oil]['A2'] * oil_value for oil, oil_value in cdu2_input[day].items())
                          + (216 - model.cdu2_A1_A2_cut_temp[p]) / (216 - 201) * sum(cdu2_sul[oil]['A1_A2'] * oil_value for oil, oil_value in cdu2_input[day].items()))
    model.constraints.add(model.mat_sul_value[p, 'CDU22A3'] * model.mat_value[p, 'CDU22A3'] == sum(cdu2_sul[oil]['A3'] * oil_value for oil, oil_value in cdu2_input[day].items()))
    model.constraints.add(model.mat_sul_value[p, 'CDU22V1'] * model.mat_value[p, 'CDU22V1'] == sum(cdu2_sul[oil]['V1'] * oil_value for oil, oil_value in cdu2_input[day].items())
                          + (model.cdu2_V1_V2_cut_temp[p] - 344) / (359 - 344) * sum(cdu2_sul[oil]['V1_V2'] * oil_value for oil, oil_value in cdu2_input[day].items()))
    model.constraints.add(model.mat_sul_value[p, 'CDU22V2'] * model.mat_value[p, 'CDU22V2'] == sum(cdu2_sul[oil]['V2'] * oil_value for oil, oil_value in cdu2_input[day].items())
                          + (359 - model.cdu2_V1_V2_cut_temp[p]) / (359 - 344) * sum(cdu2_sul[oil]['V1_V2'] * oil_value for oil, oil_value in cdu2_input[day].items()))
    model.constraints.add(model.mat_sul_value[p, 'CDU22V3'] * model.mat_value[p, 'CDU22V3'] == sum(cdu2_sul[oil]['V3'] * oil_value for oil, oil_value in cdu2_input[day].items())
                          + (model.cdu2_V3_VR_cut_temp[p] - 545) / (555 - 545) * sum(cdu2_sul[oil]['V3_VR'] * oil_value for oil, oil_value in cdu2_input[day].items()))
    model.constraints.add(model.mat_sul_value[p, 'CDU22VR'] * model.mat_value[p, 'CDU22VR'] == sum(cdu2_sul[oil]['VR'] * oil_value for oil, oil_value in cdu2_input[day].items())
                          + (555 - model.cdu2_V3_VR_cut_temp[p]) / (555 - 545) * sum(cdu2_sul[oil]['V3_VR'] * oil_value for oil, oil_value in cdu2_input[day].items()))
    # CDU2侧线比重
    model.constraints.add(model.mat_spg_value[p, 'CDU22AI'] * model.mat_value[p, 'CDU22AI'] == sum(cdu2_spg[oil]['AI'] * oil_value for oil, oil_value in cdu2_input_ratio[day].items()) * sum(cdu2_yield[oil]['AI'] * oil_value for oil, oil_value in cdu2_input[day].items())
                          + (model.cdu2_AI_A1_cut_temp[p] - 149) / (165 - 149) * sum(cdu2_spg[oil]['AI_A1'] * oil_value for oil, oil_value in cdu2_input_ratio[day].items()) * sum(cdu2_yield[oil]['AI_A1'] * oil_value for oil, oil_value in cdu2_input[day].items()))
    model.constraints.add(model.mat_spg_value[p, 'CDU22A1'] * model.mat_value[p, 'CDU22A1'] == sum(cdu2_spg[oil]['A1'] * oil_value for oil, oil_value in cdu2_input_ratio[day].items()) * sum(cdu2_yield[oil]['A1'] * oil_value for oil, oil_value in cdu2_input[day].items())
                          + (165 - model.cdu2_AI_A1_cut_temp[p]) / (165 - 149) * sum(cdu2_spg[oil]['AI_A1'] * oil_value for oil, oil_value in cdu2_input_ratio[day].items()) * sum(cdu2_yield[oil]['AI_A1'] * oil_value for oil, oil_value in cdu2_input[day].items())
                          + (model.cdu2_A1_A2_cut_temp[p] - 201) / (216 - 201) * sum(cdu2_spg[oil]['A1_A2'] * oil_value for oil, oil_value in cdu2_input_ratio[day].items()) * sum(cdu2_yield[oil]['A1_A2'] * oil_value for oil, oil_value in cdu2_input[day].items()))
    model.constraints.add(model.mat_spg_value[p, 'CDU22A2'] * model.mat_value[p, 'CDU22A2'] == sum(cdu2_spg[oil]['A2'] * oil_value for oil, oil_value in cdu2_input_ratio[day].items()) * sum(cdu2_yield[oil]['A2'] * oil_value for oil, oil_value in cdu2_input[day].items())
                          + (216 - model.cdu2_A1_A2_cut_temp[p]) / (216 - 201) * sum(cdu2_spg[oil]['A1_A2'] * oil_value for oil, oil_value in cdu2_input_ratio[day].items()) * sum(cdu2_yield[oil]['A1_A2'] * oil_value for oil, oil_value in cdu2_input[day].items()))
    model.constraints.add(model.mat_spg_value[p, 'CDU22A3'] * model.mat_value[p, 'CDU22A3'] == sum(cdu2_spg[oil]['A3'] * oil_value for oil, oil_value in cdu2_input_ratio[day].items()) * sum(cdu2_yield[oil]['A3'] * oil_value for oil, oil_value in cdu2_input[day].items()))
    model.constraints.add(model.mat_spg_value[p, 'CDU22V1'] * model.mat_value[p, 'CDU22V1'] == sum(cdu2_spg[oil]['V1'] * oil_value for oil, oil_value in cdu2_input_ratio[day].items()) * sum(cdu2_yield[oil]['V1'] * oil_value for oil, oil_value in cdu2_input[day].items())
                          + (model.cdu2_V1_V2_cut_temp[p] - 344) / (359 - 344) * sum(cdu2_spg[oil]['V1_V2'] * oil_value for oil, oil_value in cdu2_input_ratio[day].items()) * sum(cdu2_yield[oil]['V1_V2'] * oil_value for oil, oil_value in cdu2_input[day].items()))
    model.constraints.add(model.mat_spg_value[p, 'CDU22V2'] * model.mat_value[p, 'CDU22V2'] == sum(cdu2_spg[oil]['V2'] * oil_value for oil, oil_value in cdu2_input_ratio[day].items()) * sum(cdu2_yield[oil]['V2'] * oil_value for oil, oil_value in cdu2_input[day].items())
                          + (359 - model.cdu2_V1_V2_cut_temp[p]) / (359 - 344) * sum(cdu2_spg[oil]['V1_V2'] * oil_value for oil, oil_value in cdu2_input_ratio[day].items()) * sum(cdu2_yield[oil]['V1_V2'] * oil_value for oil, oil_value in cdu2_input[day].items()))
    model.constraints.add(model.mat_spg_value[p, 'CDU22V3'] * model.mat_value[p, 'CDU22V3'] == sum(cdu2_spg[oil]['V3'] * oil_value for oil, oil_value in cdu2_input_ratio[day].items()) * sum(cdu2_yield[oil]['V3'] * oil_value for oil, oil_value in cdu2_input[day].items())
                          + (model.cdu2_V3_VR_cut_temp[p] - 545) / (555 - 545) * sum(cdu2_spg[oil]['V3_VR'] * oil_value for oil, oil_value in cdu2_input_ratio[day].items()) * sum(cdu2_yield[oil]['V3_VR'] * oil_value for oil, oil_value in cdu2_input[day].items()))
    model.constraints.add(model.mat_spg_value[p, 'CDU22VR'] * model.mat_value[p, 'CDU22VR'] == sum(cdu2_spg[oil]['VR'] * oil_value for oil, oil_value in cdu2_input_ratio[day].items()) * sum(cdu2_yield[oil]['VR'] * oil_value for oil, oil_value in cdu2_input[day].items())
                          + (555 - model.cdu2_V3_VR_cut_temp[p]) / (555 - 545) * sum(cdu2_spg[oil]['V3_VR'] * oil_value for oil, oil_value in cdu2_input_ratio[day].items()) * sum(cdu2_yield[oil]['V3_VR'] * oil_value for oil, oil_value in cdu2_input[day].items()))
    # CDU2侧线残碳
    model.constraints.add(model.mat_con_value[p, 'CDU22AI'] == 0)
    model.constraints.add(model.mat_con_value[p, 'CDU22A1'] == 0)
    model.constraints.add(model.mat_con_value[p, 'CDU22A2'] == 0)
    model.constraints.add(model.mat_con_value[p, 'CDU22A3'] == 0)
    model.constraints.add(model.mat_con_value[p, 'CDU22V1'] * model.mat_value[p, 'CDU22V1'] == sum(cdu2_con[oil]['V1'] * oil_value for oil, oil_value in cdu2_input_ratio[day].items()) * sum(cdu2_yield[oil]['V1'] * oil_value for oil, oil_value in cdu2_input[day].items())
                          + (model.cdu2_V1_V2_cut_temp[p] - 344) / (359 - 344) * sum(cdu2_con[oil]['V1_V2'] * oil_value for oil, oil_value in cdu2_input_ratio[day].items()) * sum(cdu2_yield[oil]['V1_V2'] * oil_value for oil, oil_value in cdu2_input[day].items()))
    model.constraints.add(model.mat_con_value[p, 'CDU22V2'] * model.mat_value[p, 'CDU22V2'] == sum(cdu2_con[oil]['V2'] * oil_value for oil, oil_value in cdu2_input_ratio[day].items()) * sum(cdu2_yield[oil]['V2'] * oil_value for oil, oil_value in cdu2_input[day].items())
                          + (359 - model.cdu2_V1_V2_cut_temp[p]) / (359 - 344) * sum(cdu2_con[oil]['V1_V2'] * oil_value for oil, oil_value in cdu2_input_ratio[day].items()) * sum(cdu2_yield[oil]['V1_V2'] * oil_value for oil, oil_value in cdu2_input[day].items()))
    model.constraints.add(model.mat_con_value[p, 'CDU22V3'] * model.mat_value[p, 'CDU22V3'] == sum(cdu2_con[oil]['V3'] * oil_value for oil, oil_value in cdu2_input_ratio[day].items()) * sum(cdu2_yield[oil]['V3'] * oil_value for oil, oil_value in cdu2_input[day].items())
                          + (model.cdu2_V3_VR_cut_temp[p] - 545) / (555 - 545) * sum(cdu2_con[oil]['V3_VR'] * oil_value for oil, oil_value in cdu2_input_ratio[day].items()) * sum(cdu2_yield[oil]['V3_VR'] * oil_value for oil, oil_value in cdu2_input[day].items()))
    model.constraints.add(model.mat_con_value[p, 'CDU22VR'] * model.mat_value[p, 'CDU22VR'] == sum(cdu2_con[oil]['VR'] * oil_value for oil, oil_value in cdu2_input_ratio[day].items()) * sum(cdu2_yield[oil]['VR'] * oil_value for oil, oil_value in cdu2_input[day].items())
                          + (555 - model.cdu2_V3_VR_cut_temp[p]) / (555 - 545) * sum(cdu2_con[oil]['V3_VR'] * oil_value for oil, oil_value in cdu2_input_ratio[day].items()) * sum(cdu2_yield[oil]['V3_VR'] * oil_value for oil, oil_value in cdu2_input[day].items()))


# 罐区性质更新约束
def update_tank_sul_value_constraint(model, p, t):
    if p == model.periods.first():
        return (model.tank_sul_value[p, t] * model.tank_value[p, t] ==
                tank_params[t]['sul'] * (tank_params[t]['tank_inventory'] - sum(model.mat_value[p, m] for m in tank_params[t]['tank_outflows']))
                + sum(model.mat_sul_value[p, m] * model.mat_value[p, m] for m in tank_params[t]['tank_inflows']))
    else:
        prev_p = model.periods.prev(p)
        return (model.tank_sul_value[p, t] * model.tank_value[p, t] ==
                model.tank_sul_value[prev_p, t] * (tank_params[t]['tank_inventory'] - sum(model.mat_value[p, m] for m in tank_params[t]['tank_outflows']))
                + sum(model.mat_sul_value[p, m] * model.mat_value[p, m] for m in tank_params[t]['tank_inflows']))
model.update_tank_sul_value = Constraint(model.periods, model.tanks, rule=update_tank_sul_value_constraint)


def update_tank_spg_value_constraint(model, p, t):
    if p == model.periods.first():
        return (model.tank_spg_value[p, t] * model.tank_value[p, t] ==
                tank_params[t]['spg'] * (tank_params[t]['tank_inventory'] - sum(model.mat_value[p, m] for m in tank_params[t]['tank_outflows']))
                + sum(model.mat_spg_value[p, m] * model.mat_value[p, m] for m in tank_params[t]['tank_inflows']))
    else:
        prev_p = model.periods.prev(p)
        return (model.tank_spg_value[p, t] * model.tank_value[p, t] ==
                model.tank_spg_value[prev_p, t] * (tank_params[t]['tank_inventory'] - sum(model.mat_value[p, m] for m in tank_params[t]['tank_outflows']))
                + sum(model.mat_spg_value[p, m] * model.mat_value[p, m] for m in tank_params[t]['tank_inflows']))
model.update_tank_spg_value = Constraint(model.periods, model.tanks, rule=update_tank_spg_value_constraint)


def update_tank_con_value_constraint(model, p, t):
    if p == model.periods.first():
        return (model.tank_con_value[p, t] * model.tank_value[p, t] ==
                tank_params[t]['con'] * (tank_params[t]['tank_inventory'] - sum(model.mat_value[p, m] for m in tank_params[t]['tank_outflows']))
                + sum(model.mat_con_value[p, m] * model.mat_value[p, m] for m in tank_params[t]['tank_inflows']))
    else:
        prev_p = model.periods.prev(p)
        return (model.tank_con_value[p, t] * model.tank_value[p, t] ==
                model.tank_con_value[prev_p, t] * (tank_params[t]['tank_inventory'] - sum(model.mat_value[p, m] for m in tank_params[t]['tank_outflows']))
                + sum(model.mat_con_value[p, m] * model.mat_value[p, m] for m in tank_params[t]['tank_inflows']))
model.update_tank_con_value = Constraint(model.periods, model.tanks, rule=update_tank_con_value_constraint)


# 库存更新约束
def update_tank_value_constraint(model, p, t):
    if p == model.periods.first():
        return (model.tank_value[p, t] == tank_params[t]['tank_inventory']
                + sum(model.mat_value[p, m] for m in tank_params[t]['tank_inflows'])
                - sum(model.mat_value[p, m] for m in tank_params[t]['tank_outflows']))
    else:
        prev_p = model.periods.prev(p)
        return (model.tank_value[p, t] == model.tank_value[prev_p, t]
                + sum(model.mat_value[p, m] for m in tank_params[t]['tank_inflows'])
                - sum(model.mat_value[p, m] for m in tank_params[t]['tank_outflows']))
model.update_tank_value = Constraint(model.periods, model.tanks, rule=update_tank_value_constraint)


def tank_value_lower_bound_constraint(model, p, t):
    return model.tank_value[p, t] >= tank_params[t]['tank_inventory_lower']
model.tank_value_lower_bound = Constraint(model.periods, model.tanks, rule=tank_value_lower_bound_constraint)


# def tank_value_upper_bound_constraint(model, p, t):
#     return model.tank_value[p, t] <= tank_params[t]['tank_inventory_upper']
# model.tank_value_upper_bound = Constraint(model.periods, model.tanks, rule=tank_value_upper_bound_constraint)


# 氢气需求约束
def hydrogen_demand_constraint(model, p, u):
    if u != 'SPX0':
        return model.unit_load[p, u] * hydrogen_balance[u] == model.mat_value[p, f'H2T{u}']
    else:
        return (model.unit_load[p, u] * hydrogen_balance[u][1] * model.spx0_mode[p]
                + model.unit_load[p, u] * hydrogen_balance[u][0] * (1 - model.spx0_mode[p])) == model.mat_value[p, f'H2T{u}']
model.hydrogen_demand = Constraint(model.periods, list(hydrogen_balance.keys()), rule=hydrogen_demand_constraint)


# 目标函数求解
def objective_rule(model):
    end_p = model.periods.last()
    # return (sum(abs(model.tank_value[end_p, ct] - tank_params[ct]['tank_inventory']) / (tank_params[ct]['tank_inventory_upper'] - tank_params[ct]['tank_inventory_lower']) for ct in comp_tank))
    return (sum(abs(model.tank_value[end_p, ct] - tank_params[ct]['tank_inventory']) / (tank_params[ct]['tank_inventory_upper'] - tank_params[ct]['tank_inventory_lower']) for ct in comp_tank)
            + 0.001 * sum(model.mat_value[p, m] for p in model.periods for m in model.tank_out))


model.obj = Objective(expr=objective_rule, sense=minimize)
solver = SolverFactory('gams')
results = solver.solve(model, tee=True, solver='antigone')
# min_gap = 0
# max_time = 1000
# max_iter = 10000
# results = solver.solve(model, tee=True, solver='antigone', add_options=[f'option optcr={min_gap} reslim={max_time} iterlim={max_iter};'])
print(results)
print("Objective value:", value(model.obj))
tc = results.solver.termination_condition
if tc == TerminationCondition.optimal:
    print("✅ Gap 达到要求，找到最优解")
elif tc == TerminationCondition.maxTimeLimit:
    print("⏰ 到了最大时间限制 reslim")
elif tc == TerminationCondition.maxIterations:
    print("🔄 达到最大迭代次数 iterlim")
else:
    print("⚠️ 其他终止原因:", tc)

result = {}
for p in model.periods:
    period_dict = {}
    unit_dict = {}
    tank_dict = {}
    for u in model.units:
        temp = {}
        input_dict = {}
        output_dict = {}
        output_mats = unit_params[u]['unit_output']
        for m in model.mats:
            if m in output_mats:
                obj = {}
                obj['value'] = value(model.mat_value[p, m])
                obj['sul'] = value(model.mat_sul_value[p, m])
                obj['spg'] = value(model.mat_spg_value[p, m])
                obj['con'] = value(model.mat_con_value[p, m])
                if m not in mat_params.keys():
                    obj['treads'] = {}
                else:
                    mat_split_sets = mat_params[m]['mat_flows']
                    treads_dict = {}
                    for _m in mat_split_sets:
                        tread = {}
                        tread['value'] = value(model.mat_value[p, _m])
                        tread['sul'] = value(model.mat_sul_value[p, _m])
                        tread['spg'] = value(model.mat_spg_value[p, _m])
                        tread['con'] = value(model.mat_con_value[p, _m])
                        treads_dict[_m] = tread
                    obj['treads'] = treads_dict
                output_dict[m] = obj
        input_mats = unit_params[u]['unit_input']
        for m_ in model.mats:
            if m_ in input_mats:
                obj = {}
                obj['value'] = value(model.mat_value[p, m_])
                obj['sul'] = value(model.mat_sul_value[p, m_])
                obj['spg'] = value(model.mat_spg_value[p, m_])
                obj['con'] = value(model.mat_con_value[p, m_])
                input_dict[m_] = obj
        temp['load'] = value(model.unit_load[p, u])
        temp['sul'] = value(model.unit_sul_value[p, u])
        temp['spg'] = value(model.unit_spg_value[p, u])
        temp['con'] = value(model.unit_con_value[p, u])
        temp['output'] = output_dict
        temp['input'] = input_dict
        if u == 'CDU1':
            temp['cdu1_AI_A1_cut_temp'] = value(model.cdu1_AI_A1_cut_temp[p])
            temp['cdu1_A1_A2_cut_temp'] = value(model.cdu1_A1_A2_cut_temp[p])
            temp['cdu1_V1_V2_cut_temp'] = value(model.cdu1_V1_V2_cut_temp[p])
            temp['cdu1_V4_VR_cut_temp'] = value(model.cdu1_V4_VR_cut_temp[p])
        if u == 'CDU2':
            temp['cdu2_AI_A1_cut_temp'] = value(model.cdu2_AI_A1_cut_temp[p])
            temp['cdu2_A1_A2_cut_temp'] = value(model.cdu2_A1_A2_cut_temp[p])
            temp['cdu2_V1_V2_cut_temp'] = value(model.cdu2_V1_V2_cut_temp[p])
            temp['cdu2_V3_VR_cut_temp'] = value(model.cdu2_V3_VR_cut_temp[p])
        if u == 'SPX0':
            temp['mode'] = int(value(model.spx0_mode[p]))
        unit_dict[u] = temp
    period_dict['units'] = unit_dict
    for t in model.tanks:
        obj = {}
        obj['value'] = value(model.tank_value[p, t])
        obj['sul'] = value(model.tank_sul_value[p, t])
        obj['spg'] = value(model.tank_spg_value[p, t])
        obj['con'] = value(model.tank_con_value[p, t])
        obj['inflows'] = {}
        obj['outflows'] = {}
        for im in tank_params[t]['tank_inflows']:
            obj['inflows'][im] = {}
            obj['inflows'][im]['value'] = value(model.mat_value[p, im])
            obj['inflows'][im]['sul'] = value(model.mat_sul_value[p, im])
            obj['inflows'][im]['spg'] = value(model.mat_spg_value[p, im])
            obj['inflows'][im]['con'] = value(model.mat_con_value[p, im])
        for om in tank_params[t]['tank_outflows']:
            obj['outflows'][om] = {}
            obj['outflows'][om]['value'] = value(model.mat_value[p, om])
            obj['outflows'][om]['sul'] = value(model.mat_sul_value[p, om])
            obj['outflows'][om]['spg'] = value(model.mat_spg_value[p, om])
            obj['outflows'][om]['con'] = value(model.mat_con_value[p, om])
        tank_dict[t] = obj
    period_dict['tanks'] = tank_dict
    result[p] = period_dict
# json_path = file_dir + '/webapp/jjpc/data.json'
with open("pyomo_model_result1.json", "w", encoding="utf-8") as f:
    json.dump(result, f, ensure_ascii=False, indent=4)  # 格式化输出

# print('--------------------------------------------------------------------------------------------------------------------------')
# for u in model.units:
#     if u not in ['CDU1', 'CDU2', 'MDO1', 'MDO2', 'MWO1', 'MWO2']:
#         print(', '.join(f'{u}_load={value(model.unit_load[p, u]):.2f}' for p in model.periods))
#         print(', '.join(f'{u}_spg={value(model.unit_spg_value[p, u]):.2f}' for p in model.periods))
#         print(', '.join(f'{u}_sul={value(model.unit_sul_value[p, u]):.2f}' for p in model.periods))
#         print(', '.join(f'{u}_con={value(model.unit_con_value[p, u]):.2f}' for p in model.periods))
#         print('--------------------------------------------------------------------------------------------------------------------------')
# for p in model.periods:
#     for u in model.units:
#         if u not in ['CDU1', 'CDU2', 'MDO1', 'MDO2', 'MWO1', 'MWO2']:
#             # print(f'{u}_spg={value(model.unit_load[p, u]):.2f}: ', ', '.join(f'{m}_spg={value(model.mat_value[p, m]):.2f}' for m in unit_params[u]['unit_input']))
#             print(f'{u}_spg={value(model.unit_spg_value[p, u]):.2f}: ', ', '.join(f'{m}_spg={value(model.mat_spg_value[p, m]):.2f}' for m in unit_params[u]['unit_input']))
#         # print(', '.join(f'{u}={value(model.unit_load[p, u]) / unit_params[u]["rated_load"] * 100:.2f}%' for p in model.periods))



