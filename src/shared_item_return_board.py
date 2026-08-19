"""Локальный журнал выдачи общих вещей."""
from __future__ import annotations
import argparse,json
from dataclasses import asdict,dataclass
from datetime import date
from pathlib import Path
from typing import Any
class ValidationError(ValueError):pass
@dataclass(frozen=True)
class Loan:id:str;item:str;borrower:str;lent_on:date;due_on:date;returned_on:date|None
def text(value:Any,field:str)->str:
 if not isinstance(value,str) or not value.strip():raise ValidationError(f"Поле «{field}» должно быть непустой строкой.")
 return value.strip()
def day(value:Any,field:str)->date:
 try:return date.fromisoformat(text(value,field))
 except ValueError as error:raise ValidationError(f"Поле «{field}» должно иметь формат ГГГГ-ММ-ДД.") from error
def parse(payload:dict[str,Any])->list[Loan]:
 rows=payload.get("loans")
 if not isinstance(rows,list):raise ValidationError("Файл должен содержать массив «loans».")
 result=[];ids=set()
 for row in rows:
  if not isinstance(row,dict):raise ValidationError("Каждая выдача должна быть объектом.")
  ident=text(row.get("id"),"id")
  if ident in ids:raise ValidationError(f"Идентификатор «{ident}» указан дважды.")
  lent=day(row.get("lent_on"),"lent_on");due=day(row.get("due_on"),"due_on");returned=day(row["returned_on"],"returned_on") if row.get("returned_on") is not None else None
  if due<lent:raise ValidationError("due_on не может быть раньше lent_on.")
  if returned and returned<lent:raise ValidationError("returned_on не может быть раньше lent_on.")
  ids.add(ident);result.append(Loan(ident,text(row.get("item"),"item"),text(row.get("borrower"),"borrower"),lent,due,returned))
 return result
def read(path:str|Path)->list[Loan]:
 try:data=json.loads(Path(path).read_text(encoding="utf-8"))
 except FileNotFoundError as error:raise ValidationError(f"Файл не найден: {path}") from error
 except json.JSONDecodeError as error:raise ValidationError(f"Некорректный JSON: {error.msg}") from error
 if not isinstance(data,dict):raise ValidationError("Корневой элемент должен быть объектом.")
 return parse(data)
def analyze(loans:list[Loan],as_of:str|None=None,horizon:int=7)->dict[str,Any]:
 if horizon<0:raise ValidationError("horizon не может быть отрицательным.")
 today=day(as_of,"as_of") if as_of else date.today();active=[]
 for loan in loans:
  if loan.returned_on:continue
  days=(loan.due_on-today).days;state="overdue" if days<0 else "due_soon" if days<=horizon else "active"
  active.append({**asdict(loan),"lent_on":loan.lent_on.isoformat(),"due_on":loan.due_on.isoformat(),"returned_on":None,"days_to_due":days,"state":state})
 active.sort(key=lambda x:(x["state"]=="active",x["days_to_due"],x["item"].casefold()))
 return {"as_of":today.isoformat(),"summary":{"all_loans":len(loans),"active":len(active),"overdue":sum(x["state"]=="overdue" for x in active),"due_soon":sum(x["state"]=="due_soon" for x in active),"returned":sum(x.returned_on is not None for x in loans)},"active_loans":active}
def markdown(report:dict[str,Any])->str:
 labels={"overdue":"просрочено","due_soon":"скоро вернуть","active":"в срок"};s=report["summary"];lines=["# Shared Item Return Board","",f"Дата: **{report['as_of']}**. Активных выдач: **{s['active']}**. Просрочено: **{s['overdue']}**.","","| Вещь | Получатель | Выдана | Вернуть до | Осталось, дн. | Статус |","|---|---|---|---|---:|---|"]
 for row in report["active_loans"]:lines.append(f"| {row['item']} | {row['borrower']} | {row['lent_on']} | {row['due_on']} | {row['days_to_due']} | {labels[row['state']]} |")
 return "\n".join(lines)+"\n"
def main()->int:
 parser=argparse.ArgumentParser(description="Проверяет локальный журнал выдачи вещей.");parser.add_argument("ledger");parser.add_argument("--as-of");parser.add_argument("--horizon",type=int,default=7);parser.add_argument("--format",choices=("markdown","json"),default="markdown");parser.add_argument("--output");args=parser.parse_args()
 try:report=analyze(read(args.ledger),args.as_of,args.horizon)
 except ValidationError as error:parser.error(str(error))
 content=markdown(report) if args.format=="markdown" else json.dumps(report,ensure_ascii=False,indent=2)+"\n"
 if args.output:Path(args.output).parent.mkdir(parents=True,exist_ok=True);Path(args.output).write_text(content,encoding="utf-8");print(f"Отчёт сохранён: {args.output}")
 else:print(content,end="")
 return 0
if __name__=="__main__":raise SystemExit(main())
