# -*- coding: utf-8 -*-
# @Time : 2025/5/23 下午6:55
# @Author : hanoch
# @File : jjpc_get_params.py
# @Project : RefineryUS

import pymysql
import ast
from collections import Counter
import random
import numpy as np
import json


def has_duplicates(lst):
    counts = Counter(lst)
    return [(item, count) for item, count in counts.items() if count > 1]


def get_all_mats():
    unit_in = []
    unit_out = []
    tank_in = []
    tank_out = []
    mat_split = []
    conn = pymysql.connect(host='localhost', port=3306, user='jjshdpeds', passwd='ecust@2023', db='refining_model')
    cur = conn.cursor()
    sql = "SELECT unit_input, unit_output FROM jjpc_units"
    cur.execute(sql)
    sql_result = cur.fetchall()
    for row in sql_result:
        row_data1 = str(row[0])
        if row_data1 != '':
            mats = row_data1.split(', ')
            unit_in.extend(mats)
        row_data2 = str(row[1])
        if row_data2 != '':
            mats = row_data2.split(', ')
            unit_out.extend(mats)
    # print(has_duplicates(unit_in))
    # print(has_duplicates(unit_out))
    sql = "SELECT tank_inflows, tank_outflows FROM jjpc_virtual_tanks"
    cur.execute(sql)
    sql_result = cur.fetchall()
    for row in sql_result:
        row_data1 = str(row[0])
        if row_data1 != '':
            mats = row_data1.split(', ')
            tank_in.extend(mats)
        row_data2 = str(row[1])
        if row_data2 != '':
            mats = row_data2.split(', ')
            tank_out.extend(mats)
    # print(has_duplicates(tank_in))
    # print(has_duplicates(tank_out))
    sql = "SELECT mat_split_sets FROM jjpc_mat_flows"
    cur.execute(sql)
    sql_result = cur.fetchall()
    for row in sql_result:
        row_data = str(row[0])
        if row_data != '':
            mats = row_data.split(', ')
            mat_split.extend(mats)
    # print(has_duplicates(mat_split))
    # print(tank_out)
    for mat in mat_split:
        if mat not in (tank_in + unit_in):
            print(mat)
    cur.close()
    conn.close()
    # print(has_duplicates(unit_out+tank_out+mat_split))
    all_mats = unit_out + tank_out + mat_split
    for mat in unit_in:
        if mat not in all_mats:
            all_mats.append(mat)
    return all_mats, tank_in, tank_out


def get_params(seed=100):
    random.seed(seed)
    unit_params = {}
    tank_params = {}
    mat_params = {}
    hydrogen_balance = {}
    conn = pymysql.connect(host='localhost', port=3306, user='root', passwd='123456', db='refining_model')
    cur = conn.cursor()
    sql = "SELECT unit_id, unit_name, rated_load, max_load_factor, min_load_factor, unit_input, unit_output, base_yield, spg_db_yield, sul_db_yield, con_db_yield FROM jjpc_units"
    cur.execute(sql)
    sql_result = cur.fetchall()
    for row in sql_result:
        unit_params[row[0]] = {}
        unit_params[row[0]]['unit_name'] = row[1]
        unit_params[row[0]]['rated_load'] = int(row[2])
        unit_params[row[0]]['max_load_factor'] = float(row[3])
        unit_params[row[0]]['min_load_factor'] = float(row[4])
        unit_params[row[0]]['unit_input'] = row[5].split(', ') if row[5] else []
        unit_params[row[0]]['unit_output'] = row[6].split(', ') if row[6] else []
        if row[0] != 'SPX0':
            unit_params[row[0]]['base_yield'] = [float(y) for y in row[7].split(', ')] if row[7] else []
        else:
            unit_params[row[0]]['base_yield'] = [[float(y) for y in yield_str.split(', ')] for yield_str in row[7].split(' | ')]
        unit_params[row[0]]['spg_db_yield'] = row[8].split(', ') if row[8] else []
        unit_params[row[0]]['sul_db_yield'] = row[9].split(', ') if row[9] else []
        unit_params[row[0]]['con_db_yield'] = row[10].split(', ') if row[10] else []
    # print(unit_params)
    sql = "SELECT tank_id, tank_name, tank_inventory, tank_inventory_upper, tank_inventory_lower, tank_inflows, tank_outflows, physical_tank_group, spg, sul, con FROM jjpc_virtual_tanks"
    cur.execute(sql)
    sql_result = cur.fetchall()
    for row in sql_result:
        tank_params[row[0]] = {}
        tank_params[row[0]]['tank_name'] = row[1]
        # tank_params[row[0]]['tank_inventory'] = float(row[2])
        min_ratio = 0.05  # 保证至少选在 lower 以上 5%
        r = random.betavariate(2, 5)  # 越偏向下限，值越接近 0
        r = min_ratio + (1 - min_ratio) * r  # 强制偏移到 [min_ratio, 1]
        tank_params[row[0]]['tank_inventory'] = float(row[4]) + r * (float(row[3]) - float(row[4]))
        tank_params[row[0]]['tank_inventory_upper'] = float(row[3])
        tank_params[row[0]]['tank_inventory_lower'] = float(row[4])
        tank_params[row[0]]['tank_inflows'] = row[5].split(', ') if row[5] else []
        tank_params[row[0]]['tank_outflows'] = row[6].split(', ') if row[6] else []
        tank_params[row[0]]['physical_tank_group'] = row[7].split(', ') if row[7] else []
        # tank_params[row[0]]['spg'] = 0
        # tank_params[row[0]]['sul'] = 0
        # tank_params[row[0]]['con'] = 0
        tank_params[row[0]]['spg'] = float(row[8]) if row[8] else 0
        tank_params[row[0]]['sul'] = float(row[9]) if row[9] else 0
        tank_params[row[0]]['con'] = float(row[10]) if row[10] else 0
    # print(tank_params)
    sql = "SELECT mat, mat_split_sets, spg, sul, con FROM jjpc_mat_flows"
    cur.execute(sql)
    sql_result = cur.fetchall()
    for row in sql_result:
        mat_params[row[0]] = {}
        mat_params[row[0]]['mat_flows'] = row[1].split(', ') if row[1] else []
        mat_params[row[0]]['spg'] = float(row[2]) if row[2] else 0
        mat_params[row[0]]['sul'] = float(row[3]) if row[3] else 0
        mat_params[row[0]]['con'] = float(row[4]) if row[4] else 0
    # print(mat_params)
    # sql = "SELECT para_name, mat_sets FROM spc_special_sets"
    # cur.execute(sql)
    # sql_result = cur.fetchall()
    # for row in sql_result:
    #     special_sets[row[0]] = ast.literal_eval(row[1])
    # # print(special_sets)
    sql = "SELECT unit, hydrogen_demand_factor FROM jjpc_h2b"
    cur.execute(sql)
    sql_result = cur.fetchall()
    for row in sql_result:
        if row[0] != 'SPX0':
            hydrogen_balance[row[0]] = float(row[1])
        else:
            hydrogen_balance[row[0]] = [float(f) for f in row[1].split(', ')]
    # print(hydrogen_balance)
    cur.close()
    conn.close()
    return unit_params, tank_params, mat_params, hydrogen_balance


def get_tank_paras(tanks):
    conn = pymysql.connect(host='localhost', port=3306, user='root', passwd='123456', db='refining_model')
    cur = conn.cursor()
    tank_init_value = {}
    tank_max_value = {}
    tank_min_value = {}
    for tank in tanks:
        sql = f"SELECT tank_inventory, tank_inventory_upper, tank_inventory_lower FROM jjpc_physical_tanks WHERE tank_id = '{tank}'"
        cur.execute(sql)
        sql_result = cur.fetchone()
        tank_init_value[tank] = float(sql_result[0])
        tank_max_value[tank] = float(sql_result[1])
        tank_min_value[tank] = float(sql_result[2])
    cur.close()
    conn.close()
    return tank_init_value, tank_max_value, tank_min_value


def update_tank_paras():
    conn = pymysql.connect(host='localhost', port=3306, user='root', passwd='123456', db='refining_model')
    cur = conn.cursor()
    virtual_tanks = []
    sql = "SELECT tank_id FROM jjpc_virtual_tanks"
    cur.execute(sql)
    sql_result = cur.fetchall()
    for row in sql_result:
        virtual_tanks.append(str(row[0]))
    for virtual_tank in virtual_tanks:
        tank_params = {}
        tank_params['virtual_tank'] = virtual_tank
        tank_params['physical_tank_group'] = []
        tank_params['tank_inventory'] = 0
        tank_params['tank_inventory_upper'] = 0
        tank_params['tank_inventory_lower'] = 0
        tank_params['spg'] = 0
        tank_params['sul'] = 0
        tank_params['con'] = 0
        sql = (f"SELECT tank_id, tank_inventory, tank_inventory_upper, tank_inventory_lower, spg, sul, con "
               f"FROM jjpc_physical_tanks WHERE virtual_tank_id = '{virtual_tank}'")
        cur.execute(sql)
        sql_result = cur.fetchall()
        for row in sql_result:
            tank_params['physical_tank_group'].append(row[0])
            tank_params['tank_inventory'] += float(row[1])
            tank_params['tank_inventory_upper'] += float(row[2])
            tank_params['tank_inventory_lower'] += float(row[3])
            if row[4]:
                tank_params['spg'] += float(row[4]) * float(row[1])
            else:
                tank_params['spg'] += 0
            if row[5]:
                tank_params['sul'] += float(row[5]) * float(row[1])
            else:
                tank_params['sul'] += 0
            if row[6]:
                tank_params['con'] += float(row[6]) * float(row[1])
            else:
                tank_params['con'] += 0
        tank_params['tank_inventory'] = np.clip(
            tank_params['tank_inventory'],
            tank_params['tank_inventory_lower'],
            tank_params['tank_inventory_upper']
        )
        print(tank_params)
        sql = ("UPDATE jjpc_virtual_tanks "
               "SET tank_inventory = %s, tank_inventory_upper = %s, tank_inventory_lower = %s, physical_tank_group = %s, spg = %s, sul = %s, con = %s "
               "WHERE tank_id = %s ")
        cur.execute(sql, (tank_params['tank_inventory'],
                          tank_params['tank_inventory_upper'],
                          tank_params['tank_inventory_lower'],
                          ', '.join(tank_params['physical_tank_group']),
                          tank_params['spg'] / tank_params['tank_inventory_upper'],
                          tank_params['sul'] / tank_params['tank_inventory_upper'],
                          tank_params['con'] / tank_params['tank_inventory_upper'],
                          virtual_tank))

        conn.commit()
    cur.close()
    conn.close()


def get_cdu_info(info_type='wbal'):
    conn = pymysql.connect(host='localhost', port=3306, user='root', passwd='123456', db='refining_model')
    cur = conn.cursor()
    cdu1_info = {}
    cdu2_info = {}
    if info_type != 'con':
        sql = f"SELECT oil_id, AI, AI_A1, A1, A1_A2, A2, A3, V1, V1_V2, V2, V3, V4, V4_VR, VR FROM jjpc_cdu1_{info_type}"
        cur.execute(sql)
        sql_result = cur.fetchall()
        for row in sql_result:
            cdu1_info[str(row[0])] = {}
            cdu1_info[str(row[0])]['AI'] = float(row[1])
            cdu1_info[str(row[0])]['AI_A1'] = float(row[2])
            cdu1_info[str(row[0])]['A1'] = float(row[3])
            cdu1_info[str(row[0])]['A1_A2'] = float(row[4])
            cdu1_info[str(row[0])]['A2'] = float(row[5])
            cdu1_info[str(row[0])]['A3'] = float(row[6])
            cdu1_info[str(row[0])]['V1'] = float(row[7])
            cdu1_info[str(row[0])]['V1_V2'] = float(row[8])
            cdu1_info[str(row[0])]['V2'] = float(row[9])
            cdu1_info[str(row[0])]['V3'] = float(row[10])
            cdu1_info[str(row[0])]['V4'] = float(row[11])
            cdu1_info[str(row[0])]['V4_VR'] = float(row[12])
            cdu1_info[str(row[0])]['VR'] = float(row[13])
        sql = f"SELECT oil_id, AI, AI_A1, A1, A1_A2, A2, A3, V1, V1_V2, V2, V3, V3_VR, VR FROM jjpc_cdu2_{info_type}"
        cur.execute(sql)
        sql_result = cur.fetchall()
        for row in sql_result:
            cdu2_info[str(row[0])] = {}
            cdu2_info[str(row[0])]['AI'] = float(row[1])
            cdu2_info[str(row[0])]['AI_A1'] = float(row[2])
            cdu2_info[str(row[0])]['A1'] = float(row[3])
            cdu2_info[str(row[0])]['A1_A2'] = float(row[4])
            cdu2_info[str(row[0])]['A2'] = float(row[5])
            cdu2_info[str(row[0])]['A3'] = float(row[6])
            cdu2_info[str(row[0])]['V1'] = float(row[7])
            cdu2_info[str(row[0])]['V1_V2'] = float(row[8])
            cdu2_info[str(row[0])]['V2'] = float(row[9])
            cdu2_info[str(row[0])]['V3'] = float(row[10])
            cdu2_info[str(row[0])]['V3_VR'] = float(row[11])
            cdu2_info[str(row[0])]['VR'] = float(row[12])
    else:
        sql = f"SELECT oil_id, V1, V1_V2, V2, V3, V4, V4_VR, VR FROM jjpc_cdu1_{info_type}"
        cur.execute(sql)
        sql_result = cur.fetchall()
        for row in sql_result:
            cdu1_info[str(row[0])] = {}
            cdu1_info[str(row[0])]['V1'] = float(row[1])
            cdu1_info[str(row[0])]['V1_V2'] = float(row[2])
            cdu1_info[str(row[0])]['V2'] = float(row[3])
            cdu1_info[str(row[0])]['V3'] = float(row[4])
            cdu1_info[str(row[0])]['V4'] = float(row[5])
            cdu1_info[str(row[0])]['V4_VR'] = float(row[6])
            cdu1_info[str(row[0])]['VR'] = float(row[7])
        sql = f"SELECT oil_id, V1, V1_V2, V2, V3, V3_VR, VR FROM jjpc_cdu2_{info_type}"
        cur.execute(sql)
        sql_result = cur.fetchall()
        for row in sql_result:
            cdu2_info[str(row[0])] = {}
            cdu2_info[str(row[0])]['V1'] = float(row[1])
            cdu2_info[str(row[0])]['V1_V2'] = float(row[2])
            cdu2_info[str(row[0])]['V2'] = float(row[3])
            cdu2_info[str(row[0])]['V3'] = float(row[4])
            cdu2_info[str(row[0])]['V3_VR'] = float(row[5])
            cdu2_info[str(row[0])]['VR'] = float(row[6])
    cur.close()
    conn.close()
    return cdu1_info, cdu2_info


def update_cdu_info():
    conn = pymysql.connect(host='localhost', port=3306, user='root', passwd='123456', db='refining_model')
    cur = conn.cursor()
    cdu1_info = {}
    cdu2_info = {}
    sql = "SELECT oil_id, AI, AI_A1, A1, A1_A2, A2, A3, V1, V1_V2, V2, V3, V4, V4_VR, VR FROM jjpc_cdu1_sul"
    cur.execute(sql)
    sql_result = cur.fetchall()
    for row in sql_result:
        cdu1_info[str(row[0])] = {}
        cdu1_info[str(row[0])]['AI'] = float(row[1])
        cdu1_info[str(row[0])]['AI_A1'] = float(row[2])
        cdu1_info[str(row[0])]['A1'] = float(row[3])
        cdu1_info[str(row[0])]['A1_A2'] = float(row[4])
        cdu1_info[str(row[0])]['A2'] = float(row[5])
        cdu1_info[str(row[0])]['A3'] = float(row[6])
        cdu1_info[str(row[0])]['V1'] = float(row[7])
        cdu1_info[str(row[0])]['V1_V2'] = float(row[8])
        cdu1_info[str(row[0])]['V2'] = float(row[9])
        cdu1_info[str(row[0])]['V3'] = float(row[10])
        cdu1_info[str(row[0])]['V4'] = float(row[11])
        cdu1_info[str(row[0])]['V4_VR'] = float(row[12])
        cdu1_info[str(row[0])]['VR'] = float(row[13])
    sql = "SELECT oil_id, AI, AI_A1, A1, A1_A2, A2, A3, V1, V1_V2, V2, V3, V3_VR, VR FROM jjpc_cdu2_sul"
    cur.execute(sql)
    sql_result = cur.fetchall()
    for row in sql_result:
        cdu2_info[str(row[0])] = {}
        cdu2_info[str(row[0])]['AI'] = float(row[1])
        cdu2_info[str(row[0])]['AI_A1'] = float(row[2])
        cdu2_info[str(row[0])]['A1'] = float(row[3])
        cdu2_info[str(row[0])]['A1_A2'] = float(row[4])
        cdu2_info[str(row[0])]['A2'] = float(row[5])
        cdu2_info[str(row[0])]['A3'] = float(row[6])
        cdu2_info[str(row[0])]['V1'] = float(row[7])
        cdu2_info[str(row[0])]['V1_V2'] = float(row[8])
        cdu2_info[str(row[0])]['V2'] = float(row[9])
        cdu2_info[str(row[0])]['V3'] = float(row[10])
        cdu2_info[str(row[0])]['V3_VR'] = float(row[11])
        cdu2_info[str(row[0])]['VR'] = float(row[12])

    for oil, oil_value in cdu1_info.items():
        # sql = "SELECT oil_id, AI, AI_A1, A1, A1_A2, A2, A3, V1, V1_V2, V2, V3, V4, V4_VR, VR FROM jjpc_cdu1_sul"
        sql1 = ("UPDATE jjpc_cdu1_sul "
                "SET AI = %s, AI_A1 = %s, A1 = %s, A1_A2 = %s, A2 = %s, A3 = %s, V1 = %s, V1_V2 = %s, V2 = %s, V3 = %s, V4 = %s, V4_VR = %s, VR = %s "
                "WHERE oil_id = %s ")
        cur.execute(sql1, (oil_value['AI'] * 100,
                           oil_value['AI_A1'] * 100,
                           oil_value['A1'] * 100,
                           oil_value['A1_A2'] * 100,
                           oil_value['A2'] * 100,
                           oil_value['A3'] * 100,
                           oil_value['V1'] * 100,
                           oil_value['V1_V2'] * 100,
                           oil_value['V2'] * 100,
                           oil_value['V3'] * 100,
                           oil_value['V4'] * 100,
                           oil_value['V4_VR'] * 100,
                           oil_value['VR'] * 100,
                           oil))
    conn.commit()
    cur.close()
    conn.close()


def delete_cdu_info(oils):
    conn = pymysql.connect(host='localhost', port=3306, user='root', passwd='123456', db='refining_model')
    cur = conn.cursor()
    for oil in oils:
        sql = f"DELETE FROM jjpc_cdu1_wbal WHERE oil_id = '{oil}'"
        cur.execute(sql)
        sql = f"DELETE FROM jjpc_cdu2_wbal WHERE oil_id = '{oil}'"
        cur.execute(sql)
    conn.commit()
    cur.close()
    conn.close()


def get_cdu_input(days, oils, load, seed):
    cdu_input = []
    crude_blend_ratio = []
    random.seed(seed)
    for _ in range(days):
        selected_oils = random.sample(oils, 3)
        # 先给每种油分配最小值 1000，总共 3000
        base_amount = 1000
        remaining = load - base_amount * 3

        # 生成两个随机切点来分配剩余的 7000
        cut1 = random.randint(0, remaining)
        cut2 = random.randint(0, remaining - cut1)
        extra = [cut1, cut2, remaining - cut1 - cut2]

        # 将 extra 加到 base 上，组成最终的油量分布
        oil_amounts = [base_amount + x for x in extra]
        oil_amounts_ratio = [x / load for x in oil_amounts]
        oil_dict = dict(zip(selected_oils, oil_amounts))
        oil_dict_ratio = dict(zip(selected_oils, oil_amounts_ratio))
        cdu_input.append(oil_dict)
        crude_blend_ratio.append(oil_dict_ratio)
    return cdu_input, crude_blend_ratio



if __name__ == '__main__':
    pass



