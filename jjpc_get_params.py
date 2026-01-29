import pymysql
import random

def get_params(seed=100):
    random.seed(seed)
    unit_params, tank_params, mat_params, hydrogen_balance = {}, {}, {}, {}
    # 请确保数据库连接信息正确
    conn = pymysql.connect(host='localhost', port=3306, user='root', passwd='123456', db='refining_model')
    cur = conn.cursor()
    
    # 装置参数：增加 replace(' ', '') 确保物料名干净
    sql = "SELECT unit_id, unit_name, rated_load, max_load_factor, min_load_factor, unit_input, unit_output, base_yield, sul_db_limit FROM jjpc_units"
    cur.execute(sql)
    for row in cur.fetchall():
        unit_params[row[0]] = {
            'unit_name': row[1], 
            'rated_load': float(row[2]), 
            'max_load_factor': float(row[3]),
            'min_load_factor': float(row[4]), 
            'unit_input': [x.strip() for x in row[5].replace(' ', '').split(',')] if row[5] else [],
            'unit_output': [x.strip() for x in row[6].replace(' ', '').split(',')] if row[6] else [],
            'base_yield': [float(y) for y in row[7].replace(' ', '').split(',')] if row[7] else [],
            'sul_db_limit': float(row[8]) if row[8] else -999
        }

    # 罐区参数
    sql = "SELECT tank_id, tank_inventory, tank_inventory_upper, tank_inventory_lower, tank_inflows, tank_outflows, spg, sul, con FROM jjpc_virtual_tanks"
    cur.execute(sql)
    for row in cur.fetchall():
        tank_params[row[0]] = {
            'tank_inventory': float(row[1]), 
            'tank_inventory_upper': float(row[2]),
            'tank_inventory_lower': float(row[3]), 
            'tank_inflows': [x.strip() for x in row[4].replace(' ', '').split(',')] if row[4] else [],
            'tank_outflows': [x.strip() for x in row[5].replace(' ', '').split(',')] if row[5] else [],
            'spg': float(row[6]), 'sul': float(row[7]), 'con': float(row[8])
        }

    # 分流参数
    sql = "SELECT mat, mat_split_sets, spg, sul, con FROM jjpc_mat_flows"
    cur.execute(sql)
    for row in cur.fetchall():
        mat_params[row[0]] = {
            'mat_flows': [x.strip() for x in row[1].replace(' ', '').split(',')] if row[1] else [],
            'spg': float(row[2]), 'sul': float(row[3]), 'con': float(row[4])
        }
    
    cur.close()
    conn.close()
    return unit_params, tank_params, mat_params, hydrogen_balance

def get_product_prices():
    conn = pymysql.connect(host='localhost', port=3306, user='root', passwd='123456', db='refining_model')
    cur = conn.cursor()
    sql = "SELECT 产品来源, 产品价格 FROM jjpc_products"
    cur.execute(sql)
    prices = {row[0].strip(): float(row[1]) for row in cur.fetchall() if row[0] and row[1] is not None}
    cur.close()
    conn.close()
    return prices