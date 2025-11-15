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

t_ASSIGN = r'='
t_SEMI = r';'
t_PLUS = r'\+'
t_MINUS = r'-'
t_TIMES = r'\*'
t_DIV = r'/'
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
    print(f"[Lexical error] Line {t.lineno}: Illegal character '{t.value[0]}'")
    t.lexer.skip(1)

lexer = lex.lex()

# ---------------------------
# SEMÁNTICA / TIPO / TABLA
# ---------------------------
TYPE_INT = 'int'
TYPE_FLOAT = 'float'
TYPE_ERROR = 'error'

symbol_table = {}  # name -> {'type':..., 'line':...}
semantic_errors = []

def declare(name, typ, lineno):
    if name in symbol_table:
        prev = symbol_table[name]['line']
        semantic_errors.append((lineno, f"Redeclaration of '{name}' (previous at line {prev})"))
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
    if dest == TYPE_FLOAT and src == TYPE_INT: return True  # promotion
    return False

# ---------------------------
# CODIGO INTERMEDIO (TRES DIRECCIONES)
# ---------------------------
tac = []  # list of (op, a, b, c) or strings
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
    declare(name, typ, lineno)
    expr_type, expr_place = p[4]
    if not compatible(typ, expr_type):
        semantic_errors.append((lineno, f"Type error: cannot assign {expr_type} to {typ} variable '{name}'"))
    emit(f"{name} = {expr_place}")
    p[0] = ('decl_init', typ, name, p[4])

def p_stmt_assign(p):
    "stmt : ID ASSIGN expression SEMI"
    name = p[1]; lineno = p.lineno(1)
    expr_type, expr_place = p[3]
    if not exists(name):
        semantic_errors.append((lineno, f"Undeclared variable '{name}'"))
    else:
        dest_type = get_type(name)
        if not compatible(dest_type, expr_type):
            semantic_errors.append((lineno, f"Type error: cannot assign {expr_type} to {dest_type} variable '{name}'"))
    emit(f"{name} = {expr_place}")
    p[0] = ('assign', name, p[3])

def p_stmt_print(p):
    "stmt : PRINT LPAREN expression RPAREN SEMI"
    expr_type, expr_place = p[3]
    emit(f'print {expr_place}')
    p[0] = ('print', p[3])

def p_stmt_if(p):
    """stmt : IF LPAREN expression RPAREN stmt
            | IF LPAREN expression RPAREN stmt ELSE stmt"""
    if len(p) == 6:
        # if (expr) stmt
        expr_type, expr_place = p[3]
        label_end = new_label()
        # evaluate expr (already gives a place), then branch
        emit(f"ifFalse {expr_place} goto {label_end}")
        # stmt code is generated via recursive parse actions (already emitted)
        # after stmt:
        emit(f"label {label_end}")
        p[0] = ('if', p[3], p[5])
    else:
        # if (expr) stmt else stmt
        expr_type, expr_place = p[3]
        label_else = new_label()
        label_end = new_label()
        emit(f"ifFalse {expr_place} goto {label_else}")
        # then-part (p[6]) already emitted
        emit(f"goto {label_end}")
        emit(f"label {label_else}")
        # else-part p[8]
        emit(f"label {label_end}")
        p[0] = ('ifelse', p[3], p[5], p[8])

def p_stmt_while(p):
    "stmt : WHILE LPAREN expression RPAREN stmt"
    # while: create loop structure with labels
    start = new_label()
    end = new_label()
    emit(f"label {start}")
    expr_type, expr_place = p[3]
    emit(f"ifFalse {expr_place} goto {end}")
    # body (p[6]) code generated
    emit(f"goto {start}")
    emit(f"label {end}")
    p[0] = ('while', p[3], p[6])

# types
def p_type_int(p):
    "type : INT_KW"
    p[0] = TYPE_INT

def p_type_float(p):
    "type : FLOAT_KW"
    p[0] = TYPE_FLOAT

# expressions: binary ops produce a temp with result and type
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
        semantic_errors.append((lineno, f"Undeclared variable '{name}'"))
        p[0] = (TYPE_ERROR, name)
    else:
        p[0] = (get_type(name), name)

def p_factor_paren(p):
    "factor : LPAREN expression RPAREN"
    p[0] = p[2]

def p_error(p):
    if p:
        print(f"[Syntax error] Line {p.lineno}: Unexpected token {p.value}")
    else:
        print("[Syntax error] Unexpected end of input")

parser = yacc.yacc()

# ---------------------------
# MAIN / IO
# ---------------------------
def analyze_file(path):
    with open(path, 'r', encoding='utf-8') as f:
        data = f.read()

    print("=== INPUT ===")
    print(data.rstrip())
    print("=============\n")

    # tokens listing
    print("Tokens (lexical):")
    temp_lex = lex.lex()  # new instance
    temp_lex.input(data)
    for tok in temp_lex:
        print(f"  Line {tok.lineno}, type={tok.type}, value={tok.value}")
    print("")

    # reset globals
    global symbol_table, semantic_errors, tac, temp_count, label_count
    symbol_table = {}
    semantic_errors = []
    tac = []
    temp_count = 0
    label_count = 0

    # parse and generate
    parser.parse(data, lexer=lexer)

    # report semantic errors
    if semantic_errors:
        print("Semantic / type errors:")
        for ln, msg in semantic_errors:
            print(f"  Line {ln}: {msg}")
    else:
        print("No semantic errors detected.")

    # show symbol table
    print("\nSymbol table:")
    if symbol_table:
        for name, info in symbol_table.items():
            print(f"  {name} : {info['type']}   (declared at line {info['line']})")
    else:
        print("  (empty)")

    # write TAC to file
    out_tac = "salida.tac"
    with open(out_tac, 'w', encoding='utf-8') as fout:
        for i, instr in enumerate(tac, start=1):
            fout.write(f"{i:03}: {instr}\n")
    print(f"\nIntermediate code (three-address) written to: {out_tac}")

if __name__ == '__main__':
    if len(sys.argv) < 2:
        print("Usage: python compiler_full.py <input_file.txt>")
        sys.exit(1)
    analyze_file(sys.argv[1])
