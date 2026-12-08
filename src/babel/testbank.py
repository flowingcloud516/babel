"""Generate 500 unique arithmetic questions for import and workflow testing."""
from .domain import parse_question
from .excel import write_excel


def generate(path):
    questions=[]
    for i in range(500):
        a=i+11;b=i%19+2
        if i<170:
            correct=i%2==0;value=a+b if correct else a+b+1
            row=['数学','整数加法','判断题',f'{a} + {b} = {value}，是否正确？','','正确' if correct else '错误',f'{a} + {b} 的正确结果为 {a+b}。','自动生成测试题']
        elif i<340:
            values=[a+b,a+b+1,a+b-1,a+b+2];shift=i%4;values=values[shift:]+values[:shift]
            answer=chr(65+values.index(a+b))
            row=['数学','整数加法','单选题',f'{a} + {b} 的结果是多少？','\n'.join(f'{chr(65+j)}. {v}' for j,v in enumerate(values)),answer,f'将 {a} 与 {b} 相加，得到 {a+b}。','自动生成测试题']
        else:
            values=[a,a+1,a+2,a+3];answer=','.join(chr(65+j) for j,v in enumerate(values) if v%2==0)
            row=['数学','奇数与偶数','多选题',f'从 {a} 到 {a+3} 的以下整数中，哪些是偶数？','\n'.join(f'{chr(65+j)}. {v}' for j,v in enumerate(values)),answer,'偶数能被 2 整除。正确值为：'+ '、'.join(str(v) for v in values if v%2==0)+'。\n\n'+('测试长解析：检查整数除以 2 的余数，余数为 0 则为偶数。\n'*12 if i%10==0 else ''),'自动生成测试题']
        questions.append(parse_question(row))
    write_excel(path,[q.to_dict() for q in questions])


if __name__=='__main__':generate('examples/Babel-500道测试题.xlsx')
