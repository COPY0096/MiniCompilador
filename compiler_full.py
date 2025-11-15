# compiler_full.py

import sys
import ply.lex as lex
import ply.yacc as yacc

# ---------------------------
# LÉXICO
# ---------------------------
tokens = (
    'INT_KW','FLOAT_KW',
    'ID',
    'NUM_INT','NUM_FLOAT',
    'ASSIGN','SEMI',
    'PLUS','MINUS','TIMES','DIV',
    'LT','GT','LE','GE','EQ','NE',
    'LPAREN','RPAREN','LBRACE','RBRACE',
    'IF','ELSE','WHILE',
    'PRINT'
)

reserved = {
    'int':'INT_KW',
    'float':'FLOAT_KW',
    'if':'IF',
    'else':'ELSE',
    'while':'WHILE',
    'print':'PRINT'
}

# Operadores relacionales multicarácter primero
t_EQ    = r'=='
t_NE    = r'!='
t_LE    = r'<='
t_GE    = r'>='

# Operadores / símbolos simples
t_ASSIGN = r'='
t_LT     = r'<'
t_GT     = r'>'
t_SEMI   = r';'
t_PLUS   = r'\+'
t_MINUS  = r'-'
t_TIMES  = r'\*'
t_DIV    = r'/'
t_LPAREN = r'\('
t_RPAREN = r'\)'
t_LBRACE = r'\{'
t_RBRACE = r'\}'

t_ignore = ' \t'

def t_NUM_FLOAT(t):
    r'\d+\.\d+'
    t.value = float(t.value)
    t.type = 'NUM_FLOAT'
    return t

def t_NUM_INT(t):
    r'\d+'
    t.value = int(t.value)
    t.type = 'NUM_INT'
    return t

def t_ID(t):
    r'[a-zA-Z_][a-zA-Z0-9_]*'
    t.type = reserved.get(t.value, 'ID')
    return t

def t_COMMENT(t):
    r'\/\/.*'
    pass

def t_newline(t):
    r'\n+'
    t.lexer.lineno += t.value.count("\n")

def t_error(t):
    # Mensaje de error léxico en español
    print(f"[Error léxico] Línea {t.lineno}: Carácter ilegal '{t.value[0]}'")
    t.lexer.skip(1)

# Construir lexer global
lexer = lex.lex()

# ---------------------------
# SEMÁNTICA / TIPOS / TABLA
# ---------------------------
TYPE_INT = 'int'
TYPE_FLOAT = 'float'
TYPE_ERROR = 'error'

symbol_table = {}  # name -> {'type':..., 'line':...}
semantic_errors = []

def declare(name, typ, lineno):
    if name in symbol_table:
        prev = symbol_table[name]['line']
        semantic_errors.append((lineno, f"Redeclaración de la variable '{name}' (declarada previamente en la línea {prev})"))
        return False
    symbol_table[name] = {'type': typ, 'line': lineno}
    return True

def exists(name):
    return name in symbol_table

def get_type(name):
    return symbol_table[name]['type'] if name in symbol_table else TYPE_ERROR

def result_type(t1, t2):
    if TYPE_ERROR in (t1,t2): return TYPE_ERROR
    if TYPE_FLOAT in (t1,t2): return TYPE_FLOAT
    return TYPE_INT

def compatible(dest, src):
    if dest == TYPE_ERROR or src == TYPE_ERROR: return False
    if dest == src: return True
    if dest == TYPE_FLOAT and src == TYPE_INT: return True  # promotion int->float
    return False

# ---------------------------
# CÓDIGO INTERMEDIO (TRES DIRECCIONES)
# ---------------------------
tac = []  # list of instruction strings
temp_count = 0
label_count = 0

def new_temp():
    global temp_count
    temp_count += 1
    return f"t{temp_count}"

def new_label():
    global label_count
    label_count += 1
    return f"L{label_count}"

def emit(instr):
    tac.append(instr)

# ---------------------------
# SINTAXIS (GRAMÁTICA) y GENERACIÓN
# ---------------------------
precedence = (
    ('left','PLUS','MINUS'),
    ('left','TIMES','DIV'),
)

def p_program(p):
    "program : stmt_list"
    p[0] = ('program', p[1])

def p_stmt_list_multi(p):
    "stmt_list : stmt_list stmt"
    p[0] = p[1] + [p[2]]

def p_stmt_list_single(p):
    "stmt_list : stmt"
    p[0] = [p[1]]

def p_stmt_block(p):
    "stmt : LBRACE stmt_list RBRACE"
    p[0] = ('block', p[2])

def p_stmt_decl_noinit(p):
    "stmt : type ID SEMI"
    typ = p[1]; name = p[2]; lineno = p.lineno(2)
    declare(name, typ, lineno)
    p[0] = ('decl', typ, name, None)

def p_stmt_decl_init(p):
    "stmt : type ID ASSIGN expression SEMI"
    typ = p[1]; name = p[2]; lineno = p.lineno(2)
    declared = declare(name, typ, lineno)
    expr_type, expr_place = p[4]
    if not compatible(typ, expr_type):
        semantic_errors.append((lineno, f"Error de tipo: no se puede asignar una expresión de tipo {expr_type} a la variable '{name}' de tipo {typ}"))
    # emitir asignación (si la declaración falló por redeclaración, igual emitimos para continuar)
    emit(f"{name} = {expr_place}")
    p[0] = ('decl_init', typ, name, p[4])

def p_stmt_assign(p):
    "stmt : ID ASSIGN expression SEMI"
    name = p[1]; lineno = p.lineno(1)
    expr_type, expr_place = p[3]
    if not exists(name):
        semantic_errors.append((lineno, f"Variable no declarada '{name}'"))
    else:
        dest_type = get_type(name)
        if not compatible(dest_type, expr_type):
            semantic_errors.append((lineno, f"Error de tipo: no se puede asignar una expresión de tipo {expr_type} a la variable '{name}' de tipo {dest_type}"))
    emit(f"{name} = {expr_place}")
    p[0] = ('assign', name, p[3])

def p_stmt_print(p):
    "stmt : PRINT LPAREN expression RPAREN SEMI"
    expr_type, expr_place = p[3]
    emit(f"print {expr_place}")
    p[0] = ('print', p[3])

def p_stmt_if_noelse(p):
    "stmt : IF LPAREN expression RPAREN stmt"
    # expr, stmt_if
    p[0] = ('if', p[3], p[5])

def p_stmt_if(p):
    "stmt : IF LPAREN expression RPAREN stmt ELSE stmt"
    # expression, stmt_if, stmt_else
    p[0] = ('ifelse', p[3], p[5], p[7])

def p_stmt_while(p):
    "stmt : WHILE LPAREN expression RPAREN stmt"
    start = new_label()
    end = new_label()
    emit(f"label {start}")
    expr_type, expr_place = p[3]
    emit(f"ifFalse {expr_place} goto {end}")
    # body (p[5]) already emitted by parsing the stmt subtree
    emit(f"goto {start}")
    emit(f"label {end}")
    p[0] = ('while', p[3], p[5])

# types
def p_type_int(p):
    "type : INT_KW"
    p[0] = TYPE_INT

def p_type_float(p):
    "type : FLOAT_KW"
    p[0] = TYPE_FLOAT

# expressions aritméticas
def p_expression_binop(p):
    """expression : expression PLUS term
                  | expression MINUS term"""
    t1_type, t1_place = p[1]
    t2_type, t2_place = p[3]
    res_type = result_type(t1_type, t2_type)
    tmp = new_temp()
    emit(f"{tmp} = {t1_place} {p[2]} {t2_place}")
    p[0] = (res_type, tmp)

def p_expression_term(p):
    "expression : term"
    p[0] = p[1]

def p_term_binop(p):
    """term : term TIMES factor
            | term DIV factor"""
    t1_type, t1_place = p[1]
    t2_type, t2_place = p[3]
    res_type = result_type(t1_type, t2_type)
    tmp = new_temp()
    emit(f"{tmp} = {t1_place} {p[2]} {t2_place}")
    p[0] = (res_type, tmp)

def p_term_factor(p):
    "term : factor"
    p[0] = p[1]

# comparaciones / relacionales -> devuelven int (boolean)
def p_expression_relop(p):
    """expression : expression LT expression
                  | expression GT expression
                  | expression LE expression
                  | expression GE expression
                  | expression EQ expression
                  | expression NE expression"""
    t1_type, t1_place = p[1]
    t2_type, t2_place = p[3]
    # resultado booleano como int
    res_type = TYPE_INT
    tmp = new_temp()
    emit(f"{tmp} = {t1_place} {p[2]} {t2_place}")
    p[0] = (res_type, tmp)

# factores: literales, identificadores, paréntesis
def p_factor_num_int(p):
    "factor : NUM_INT"
    p[0] = (TYPE_INT, str(p[1]))

def p_factor_num_float(p):
    "factor : NUM_FLOAT"
    p[0] = (TYPE_FLOAT, str(p[1]))

def p_factor_id(p):
    "factor : ID"
    name = p[1]; lineno = p.lineno(1)
    if not exists(name):
        semantic_errors.append((lineno, f"Variable no declarada '{name}'"))
        p[0] = (TYPE_ERROR, name)
    else:
        p[0] = (get_type(name), name)

def p_factor_paren(p):
    "factor : LPAREN expression RPAREN"
    p[0] = p[2]

def p_error(p):
    if p:
        # p.value puede ser token o lexeme; imprimimos valor legible
        val = p.value if hasattr(p, 'value') else p
        lineno = p.lineno if hasattr(p, 'lineno') else '?'
        print(f"[Error sintáctico] Línea {lineno}: Token inesperado '{val}'")
    else:
        print("[Error sintáctico] Fin de entrada inesperado")

# Construir parser sin mensajes en inglés y sin archivo parsetab
parser = yacc.yacc(debug=False, write_tables=False)

# ---------------------------
# MAIN / IO
# ---------------------------
def analyze_file(path):
    with open(path, 'r', encoding='utf-8') as f:
        data = f.read()

    print("=== ENTRADA ===")
    print(data.rstrip())
    print("=============\n")

    # tokens listing
    print("Tokens (análisis léxico):")
    temp_lex = lex.lex()  # nueva instancia para listar sin consumir el lexer global
    temp_lex.input(data)
    try:
        for tok in temp_lex:
            print(f"  Línea {tok.lineno}, tipo={tok.type}, valor={tok.value}")
    except Exception:
        # si el lexer interno arroja error, t_error ya lo impresó en español
        pass
    print("")

    # reset globals
    global symbol_table, semantic_errors, tac, temp_count, label_count
    symbol_table = {}
    semantic_errors = []
    tac = []
    temp_count = 0
    label_count = 0

    # parse and generate (usamos lexer global construido antes)
    lexer.input(data)
    lexer.lineno = 1
    parser.parse(data, lexer=lexer)

    # report semantic errors (en español)
    if semantic_errors:
        print("\nErrores semánticos / de tipo:")
        for ln, msg in semantic_errors:
            print(f"  Línea {ln}: {msg}")
    else:
        print("\nNo se detectaron errores semánticos.")

    # show symbol table (en español)
    print("\nTabla de símbolos:")
    if symbol_table:
        for name, info in symbol_table.items():
            print(f"  {name} : {info['type']}   (declarada en la línea {info['line']})")
    else:
        print("  (vacía)")

    # write TAC to file
    out_tac = "salida.tac"
    with open(out_tac, 'w', encoding='utf-8') as fout:
        for i, instr in enumerate(tac, start=1):
            fout.write(f"{i:03}: {instr}\n")
    print(f"\nCódigo intermedio (tres direcciones) escrito en: {out_tac}")

if __name__ == '__main__':
    if len(sys.argv) < 2:
        print("Uso: python compiler_full.py <archivo_fuente.txt>")
        sys.exit(1)
    analyze_file(sys.argv[1])
