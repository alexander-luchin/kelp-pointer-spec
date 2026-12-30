module

public import Mathlib

@[expose] public section

set_option linter.unusedSimpArgs false
set_option linter.unnecessarySimpa false

/-!
# Формализация аксиоматики KELP (статья 1, anchor: Аудит 7)

Кодирование: аксиомы — поля структуры `KelpAx` над сигнатурой `KelpSorts`+`KelpOps`.
Совместность = существование экземпляра (`kelp_consistent`, модель M0 из приложения В).
Теоремы = леммы, принимающие `(Ax : KelpAx S O)`.
Конвенции C0–C16 не формализуются как аксиомы: C3 instantiated в M0 (`Fin 1001`),
остальные — представления/метауровень (M1, M2) и остаются вне объектного языка.
-/

open Set
open Sum

/-! ## 0. Фиксированные словари (C5, C6) -/
inductive Status where
  | read
  | partial_
  | unreadable
inductive ClaimStatus where
  | grounded
  | derived
  | ungrounded
inductive Severity where
  | info
  | warn
  | blocking
  | fatal
inductive CheckResult where
  | pass
  | fail

/-! ## 1. Сигнатура -/
structure KelpSorts where
  Src : Type
  Pin : Type
  Reg : Type
  Addr : Type
  Obs : Type
  Hyp : Type
  Def : Type
  Clm : Type
  View : Type
  Ver : Type
  Val : Type
  Layer : Type
  Mark : Type
  Check : Type
  PropObj : Type
  ByteSeq : Type
  Severity : Type
  Serialized : Type
  Payload : Type
  Sem : Type

/-- Rec = Obs ⊎ Hyp ⊎ Def ⊎ Clm -/
def Rec (S : KelpSorts) : Type := S.Obs ⊕ S.Hyp ⊕ S.Def ⊕ S.Clm
def inO {S : KelpSorts} (o : S.Obs) : Rec S := Sum.inl o
def inH {S : KelpSorts} (h : S.Hyp) : Rec S := Sum.inr (Sum.inl h)
def inD {S : KelpSorts} (d : S.Def) : Rec S := Sum.inr (Sum.inr (Sum.inl d))
def inC {S : KelpSorts} (c : S.Clm) : Rec S := Sum.inr (Sum.inr (Sum.inr c))

structure KelpOps (S : KelpSorts) where
  ByTool : Rec S → Bool
  ByModel : Rec S → Bool
  layer : Rec S → S.Layer
  L_tool : Set S.Layer
  L_model : Set S.Layer
  pin_obs : S.Obs → S.Pin
  pin_view : S.View → S.Pin
  obs_r : S.Reg → S.Obs
  obs_d : S.Def → S.Obs
  hyp : S.Obs → Set S.Hyp
  cfH : S.Hyp → S.Val
  cfC : S.Clm → S.Val
  capO : S.Obs → S.Val
  capD : S.Def → S.Val
  capC : S.Clm → S.Val
  sev : S.Def → Severity
  blocks : S.Def → Bool
  setsCap : Severity → S.Val
  scopeD : S.Def → Set S.Addr
  scopeK : S.Check → Set S.Addr
  basis : S.Clm → Set (Rec S)
  basisStar : Rec S → Set (Rec S)
  src : S.Clm → Set S.Addr
  expand : S.Addr → Set S.Reg
  addr : S.Reg → S.Addr
  covered : S.Addr → S.View → Bool
  delivered : S.Addr → S.View → Bool
  marksC : S.Clm → Set S.Mark
  marksA : S.Addr → S.View → Set S.Mark
  mReg : S.Mark → S.Reg → Bool
  uniform : S.Mark → S.Addr → Bool
  enumerated : S.Mark → S.Addr → S.View → Bool
  status : S.Reg → Status
  st : S.Clm → ClaimStatus
  recV : S.Ver → Set (Rec S)
  contentV : Rec S → S.Ver → S.Payload
  verLE : S.Ver → S.Ver → Prop
  budget : S.View → Nat
  costSer : S.Serialized → Nat
  serView : S.View → S.Serialized
  Kobs : S.Obs → Set S.Check
  resultK : S.Check → S.Obs → CheckResult
  sem : Rec S → S.Sem
  canon : Rec S → S.Serialized
  bytesA : S.Addr → S.View → S.ByteSeq
  bytesS : S.Pin → S.Reg → S.ByteSeq
  sameReg : S.Reg → S.Reg → Bool
  asserts : S.Clm → S.PropObj → Bool
  quoteSame : S.Reg → S.Reg → S.PropObj
  answer : S.View → Set S.Clm
  viewC : S.Clm → S.View
  RegPin : S.Pin → Set S.Reg
  partOf : S.Reg → S.Reg → Prop

/-! ## 2. Производные определения (anchor §1.2, А.5) -/
def AddrV (S : KelpSorts) (O : KelpOps S) (v : S.View) : Set S.Addr :=
  {a | O.covered a v = true}

/-- marks(v) = ⋃ { marks(a,v) : a ∈ Addr(v) } — опорное определение, не аксиома -/
def marksV (S : KelpSorts) (O : KelpOps S) (v : S.View) : Set S.Mark :=
  ⋃ a ∈ AddrV S O v, O.marksA a v

def marksCSet (S : KelpSorts) (O : KelpOps S) (T : Set S.Clm) : Set S.Mark :=
  ⋃ c ∈ T, O.marksC c

def capRec (S : KelpSorts) [LE S.Val] [OrderTop S.Val] (O : KelpOps S) : Rec S → S.Val := fun r =>
  match r with
  | inl o => O.capO o
  | inr (inl _) => ⊤
  | inr (inr (inl d)) => O.capD d
  | inr (inr (inr c)) => O.capC c

def ObsStar (S : KelpSorts) (O : KelpOps S) (c : S.Clm) : Set S.Obs :=
  {o | inO o ∈ O.basisStar (inC c)}

def DStar (S : KelpSorts) (O : KelpOps S) (c : S.Clm) : Set S.Def :=
  {d | O.obs_d d ∈ ObsStar S O c ∧
       ∃ a ∈ O.scopeD d, ∃ a' ∈ O.src c, ∃ r, r ∈ O.expand a ∧ r ∈ O.expand a'}

def basisRel (S : KelpSorts) (O : KelpOps S) : Rec S → Rec S → Prop :=
  fun b c => ∃ cc : S.Clm, c = inC cc ∧ b ∈ O.basis cc

/-! ## 3. Аксиомы A1–A16 + предусловия -/
structure KelpAx (S : KelpSorts) (O : KelpOps S)
    [LinearOrder S.Val] [OrderTop S.Val] [OrderBot S.Val] where
  a1 : ∀ r, O.ByTool r ≠ O.ByModel r
  a2  : (∀ r, O.ByTool r = true → O.layer r ∈ O.L_tool) ∧
        (∀ r, O.ByModel r = true → O.layer r ∈ O.L_model) ∧
        Disjoint O.L_tool O.L_model
  a3o : ∀ o, ∃! p, O.pin_obs o = p
  a3v : ∀ v, ∃! p, O.pin_view v = p
  a4  : ∀ v v', O.verLE v v' → O.recV v ⊆ O.recV v' ∧
        ∀ r ∈ O.recV v, O.contentV r v' = O.contentV r v
  a5  : ∀ r r', O.pin_obs (O.obs_r r) ≠ O.pin_obs (O.obs_r r') →
        O.sameReg r r' = true →
        ∃ c, O.asserts c (O.quoteSame r r') = true ∧ ∃ x, x ∈ O.basis c
  a6  : ∀ v, O.costSer (O.serView v) ≤ O.budget v
  a7  : ∀ v r, r ∈ O.RegPin (O.pin_view v) → ∃ a, O.covered a v = true ∧ r ∈ O.expand a
  a8  : ∀ T : Set S.Reg, ∃ a, O.expand a = T
  a9  : ∀ v r, r ∈ O.RegPin (O.pin_view v) → O.status r = Status.partial_ →
        ∃ r', r' ∈ O.RegPin (O.pin_view v) ∧ O.partOf r' r ∧
              O.status r' = Status.unreadable ∧ O.covered (O.addr r') v = true
  a10 : ∀ m a v, O.covered a v = true → m ∈ O.marksA a v →
        (∃ r r', r ∈ O.expand a ∧ r' ∈ O.expand a ∧ r ≠ r') →
        O.uniform m a = true ∨ O.enumerated m a v = true ∨
        ∃ am, O.covered am v = true ∧
              O.expand am = {r | r ∈ O.expand a ∧ O.mReg m r = true} ∧
              m ∈ O.marksA am v
  a11 : ∀ v, (∃ c, c ∈ O.answer v) → marksV S O v ⊆ marksCSet S O (O.answer v)
  a12a : ∀ c, O.basis c = ∅ → O.capC c = ⊥
  a12b : ∀ c b, b ∈ O.basis c → O.capC c ≤ capRec S O b
  a12c : ∀ c, O.cfC c ≤ O.capC c
  a13 : ∀ c, O.st c = ClaimStatus.grounded →
        (∃ x, x ∈ O.basis c) ∧ (∃ a, a ∈ O.src c) ∧
        (∀ b ∈ O.basis c, ∃ o, b = inO o) ∧
        (∀ a ∈ O.src c, O.delivered a (O.viewC c) = true) ∧
        ¬∃ d, d ∈ DStar S O c ∧ O.blocks d = true
  a14 : ∀ o k, k ∈ O.Kobs o → O.resultK k o = CheckResult.fail →
        ∃ d, O.obs_d d = o ∧ O.scopeK k ⊆ O.scopeD d ∧ O.blocks d = true
  a15 : ∀ x y, O.sem x = O.sem y → O.canon x = O.canon y
  a16 : ∀ v r, r ∈ O.RegPin (O.pin_view v) → O.status r = Status.read →
        O.bytesA (O.addr r) v = O.bytesS (O.pin_view v) r
  /- опорное определение cap(o) как наибольшая нижняя грань -/
  capO_glb : ∀ o, (O.capO o ≤ ⊤) ∧
        (∀ h ∈ O.hyp o, O.capO o ≤ O.cfH h) ∧
        (∀ d, O.obs_d d = o → O.capO o ≤ O.capD d) ∧
        (∀ x, x ≤ ⊤ → (∀ h ∈ O.hyp o, x ≤ O.cfH h) →
              (∀ d, O.obs_d d = o → x ≤ O.capD d) → x ≤ O.capO o)
  capD_eq : ∀ d, O.capD d = O.setsCap (O.sev d)
  /- транзитивное замыкание basis: характеристика индукцией -/
  bs_incl : ∀ c, O.basis c ⊆ O.basisStar (inC c)
  bs_nonclm : ∀ r, (∀ c, r ≠ inC c) → O.basisStar r = ∅
  bs_ind : ∀ (P : Rec S → Prop) (c : S.Clm),
        (∀ b, b ∈ O.basis c → P b) →
        (∀ b, b ∈ O.basis c → ∀ z, z ∈ O.basisStar b → P z) →
        ∀ x, x ∈ O.basisStar (inC c) → P x
  wf : WellFounded (basisRel S O)

/-! ## 4. Теоремы -/

/-- A12 транзитивно: потолок не растёт вдоль всего основания. Это и есть запрет CE1. -/
theorem cap_mono_trans {S : KelpSorts} {O : KelpOps S}
    [LinearOrder S.Val] [OrderTop S.Val] [OrderBot S.Val]
    (Ax : KelpAx S O) (c : S.Clm) (x : Rec S) (hx : x ∈ O.basisStar (inC c)) :
    O.capC c ≤ capRec S O x := by
  refine WellFounded.induction
    (C := fun r => ∀ cc : S.Clm, r = inC cc → ∀ x, x ∈ O.basisStar r → O.capC cc ≤ capRec S O x)
    Ax.wf (inC c) ?_ c rfl x hx
  rintro r IH cc rfl x hx
  refine Ax.bs_ind (fun y => O.capC cc ≤ capRec S O y) cc ?base ?step x hx
  · intro b hb; exact Ax.a12b cc b hb
  · intro b hb z hz
    have hbclm : ∃ b', b = inC b' := by
      by_contra h
      have h' : ∀ c, b ≠ inC c := fun c hc => h ⟨c, hc⟩
      have hzero := Ax.bs_nonclm b h'
      rw [hzero] at hz
      simp at hz
    rcases hbclm with ⟨b', rfl⟩
    have IHb := IH (inC b') ⟨cc, rfl, hb⟩ b' rfl z hz
    have hstep : O.capC cc ≤ capRec S O (inC b') := Ax.a12b cc (inC b') hb
    have hrec : capRec S O (inC b') = O.capC b' := rfl
    rw [hrec] at hstep
    exact le_trans hstep IHb

/-- Уверенность утверждения ограничена потолком любого элемента транзитивного основания. -/
theorem cf_le_trans {S : KelpSorts} {O : KelpOps S}
    [LinearOrder S.Val] [OrderTop S.Val] [OrderBot S.Val]
    (Ax : KelpAx S O) (c : S.Clm) (x : Rec S) (hx : x ∈ O.basisStar (inC c)) :
    O.cfC c ≤ capRec S O x :=
  le_trans (Ax.a12c c) (cap_mono_trans Ax c x hx)

/-- Маркер присутствующей адресной единицы входит в маркеры вида (опорное определение marks). -/
theorem marker_in_view {S : KelpSorts} {O : KelpOps S}
    [LinearOrder S.Val] [OrderTop S.Val] [OrderBot S.Val]
    (_Ax : KelpAx S O) (a : S.Addr) (v : S.View) (m : S.Mark)
    (hc : O.covered a v = true) (hm : m ∈ O.marksA a v) : m ∈ marksV S O v := by
  simp only [marksV, AddrV, Set.mem_iUnion₂]
  exact ⟨a, hc, hm⟩

/-- Req5: при наличии ответа маркеры вида наследуются ответом (A11 + определение marks). -/
theorem marker_inherited {S : KelpSorts} {O : KelpOps S}
    [LinearOrder S.Val] [OrderTop S.Val] [OrderBot S.Val]
    (Ax : KelpAx S O) (v : S.View) (a : S.Addr) (m : S.Mark)
    (hne : ∃ c, c ∈ O.answer v) (hc : O.covered a v = true) (hm : m ∈ O.marksA a v) :
    m ∈ marksCSet S O (O.answer v) :=
  Ax.a11 v hne (marker_in_view Ax a v m hc hm)

/-- Req6/Req7 частично: заземлённое утверждение имеет непустое основание из наблюдений
    и доставленный охват (проекция A13). -/
theorem grounded_facts {S : KelpSorts} {O : KelpOps S}
    [LinearOrder S.Val] [OrderTop S.Val] [OrderBot S.Val]
    (Ax : KelpAx S O) (c : S.Clm) (hg : O.st c = ClaimStatus.grounded) :
    (∃ x, x ∈ O.basis c) ∧
    (∀ b ∈ O.basis c, ∃ o, b = inO o) ∧
    (∀ a ∈ O.src c, O.delivered a (O.viewC c) = true) := by
  rcases Ax.a13 c hg with ⟨h1, h2, h3, h4, -⟩
  exact ⟨h1, h3, h4⟩

/-! ## 5. Модель M0: совместность аксиоматики -/
inductive MAddr | a0 | aE
inductive MLayer | z | e | aM

abbrev m0S : KelpSorts := {
  Src := Unit, Pin := Unit, Reg := Unit, Addr := MAddr, Obs := Unit, Hyp := Unit,
  Def := Empty, Clm := Unit, View := Unit, Ver := Unit, Val := Fin 1001,
  Layer := MLayer, Mark := Empty, Check := Empty, PropObj := Unit, ByteSeq := Unit,
  Severity := Severity, Serialized := Unit, Payload := Unit, Sem := Unit }

abbrev m0O : KelpOps m0S := {
  ByTool := fun r => match r with
    | inl _ => true
    | inr (inl _) => true
    | inr (inr (inl d)) => nomatch d
    | inr (inr (inr _)) => false
  ByModel := fun r => match r with
    | inl _ => false
    | inr (inl _) => false
    | inr (inr (inl d)) => nomatch d
    | inr (inr (inr _)) => true
  layer := fun r => match r with
    | inl _ => MLayer.z
    | inr (inl _) => MLayer.z
    | inr (inr (inl d)) => nomatch d
    | inr (inr (inr _)) => MLayer.aM
  L_tool := {MLayer.z, MLayer.e}
  L_model := {MLayer.aM}
  pin_obs := fun _ => ()
  pin_view := fun _ => ()
  obs_r := fun _ => ()
  obs_d := fun d => by cases d
  hyp := fun _ => Set.univ
  cfH := fun _ => (1000 : Fin 1001)
  cfC := fun _ => (1000 : Fin 1001)
  capO := fun _ => (1000 : Fin 1001)
  capD := fun d => by cases d
  capC := fun _ => (1000 : Fin 1001)
  sev := fun d => by cases d
  blocks := fun d => by cases d
  setsCap := fun _ => (1000 : Fin 1001)
  scopeD := fun d => by cases d
  scopeK := fun k => by cases k
  basis := fun _ => {inO ()}
  basisStar := fun r => match r with
    | inl _ => ∅
    | inr (inl _) => ∅
    | inr (inr (inl d)) => nomatch d
    | inr (inr (inr _)) => {inO ()}
  src := fun _ => {MAddr.a0}
  expand := fun a => match a with | MAddr.a0 => Set.univ | MAddr.aE => ∅
  addr := fun _ => MAddr.a0
  covered := fun a _ => match a with | MAddr.a0 => true | MAddr.aE => false
  delivered := fun a _ => match a with | MAddr.a0 => true | MAddr.aE => false
  marksC := fun _ => ∅
  marksA := fun _ _ => ∅
  mReg := fun m => by cases m
  uniform := fun m => by cases m
  enumerated := fun m => by cases m
  status := fun _ => Status.read
  st := fun _ => ClaimStatus.grounded
  recV := fun _ => Set.univ
  contentV := fun _ _ => ()
  verLE := fun _ _ => True
  budget := fun _ => 1000
  costSer := fun _ => 1
  serView := fun _ => ()
  Kobs := fun _ => ∅
  resultK := fun k => by cases k
  sem := fun _ => ()
  canon := fun _ => ()
  bytesA := fun _ _ => ()
  bytesS := fun _ _ => ()
  sameReg := fun _ _ => true
  asserts := fun _ _ => false
  quoteSame := fun _ _ => ()
  answer := fun _ => {()}
  viewC := fun _ => ()
  RegPin := fun _ => Set.univ
  partOf := fun _ _ => False }

set_option linter.flexible false in
theorem m0_ok : KelpAx m0S m0O := {
  a1 := by
    intro r
    cases r with
    | inl _ => simp [m0O]
    | inr h =>
      cases h with
      | inl _ => simp [m0O]
      | inr h2 =>
        cases h2 with
        | inl d => cases d
        | inr _ => simp [m0O]
  a2 := by
    refine ⟨?_, ?_, ?_⟩
    · intro r hr
      cases r with
      | inl _ => simp [m0O]
      | inr h =>
        cases h with
        | inl _ => simp [m0O]
        | inr h2 =>
          cases h2 with
          | inl d => cases d
          | inr _ => cases hr
    · intro r hr
      cases r with
      | inl _ => cases hr
      | inr h =>
        cases h with
        | inl _ => cases hr
        | inr h2 =>
          cases h2 with
          | inl d => cases d
          | inr _ => simp [m0O]
    · rw [Set.disjoint_left]
      intro x hx1 hx2
      simp [m0O] at hx1 hx2
      rcases hx1 with rfl | rfl <;> simp at hx2
  a3o := fun o => ⟨_, rfl, fun _ h => h.symm⟩
  a3v := fun v => ⟨_, rfl, fun _ h => h.symm⟩
  a4 := by intro v v' _; exact ⟨fun _ _ => Set.mem_univ _, fun _ _ => rfl⟩
  a5 := by intro r r' h; exfalso; exact h rfl
  a6 := by intro v; simp [m0O]
  a7 := by intro v r _; exact ⟨MAddr.a0, rfl, Set.mem_univ _⟩
  a8 := by
    intro T
    by_cases h : (() : Unit) ∈ T
    · refine ⟨MAddr.a0, ?_⟩; ext x; simp [m0O, h]
    · refine ⟨MAddr.aE, ?_⟩; ext x; simp [m0O, h]
  a9 := by intro v r _ hs; cases hs
  a10 := by intro m a v _ hm; cases hm
  a11 := by intro v _; simp [marksV, marksCSet, AddrV, m0O]
  a12a := by intro c hc; have := Set.ext_iff.1 hc (inO ()); simp [m0O] at this
  a12b := by intro c b hb; simp [m0O] at hb; subst hb; exact le_rfl
  a12c := fun _ => le_rfl
  a13 := by
    intro c _
    refine ⟨⟨inO (), by simp [m0O]⟩, ⟨MAddr.a0, by simp [m0O]⟩, ?_, ?_, ?_⟩
    · intro b hb; simp [m0O] at hb; subst hb; exact ⟨(), rfl⟩
    · intro a ha; simp [m0O] at ha; subst ha; rfl
    · rintro ⟨d, -, -⟩; cases d
  a14 := by intro o k hk; cases hk
  a15 := by intro x y _; rfl
  a16 := by intro v r _ _; rfl
  capO_glb := by
    intro o
    refine And.intro le_rfl ?_
    refine And.intro (fun h _ => le_rfl) ?_
    refine And.intro (fun d _ => by cases d) ?_
    intro x hx _ _
    exact hx
  capD_eq := by intro d; cases d
  bs_incl := by
    intro c b hb
    simp [m0O, inC] at hb ⊢
    exact hb
  bs_nonclm := by
    intro r hnot
    cases r with
    | inl _ => rfl
    | inr tail =>
      cases tail with
      | inl _ => rfl
      | inr tail2 =>
        cases tail2 with
        | inl d => cases d
        | inr c => exact absurd rfl (hnot c)
  bs_ind := by
    intro P c hb _ x hx
    simp [m0O] at hx
    subst hx
    exact hb (inO ()) (by simp [m0O])
  wf := ⟨by
    intro x
    cases x with
    | inl _ => exact Acc.intro _ (fun _ h => by rcases h with ⟨cc, h1, -⟩; cases h1)
    | inr h =>
      cases h with
      | inl _ => exact Acc.intro _ (fun _ h => by rcases h with ⟨cc, h1, -⟩; cases h1)
      | inr h2 =>
        cases h2 with
        | inl d => cases d
        | inr c =>
          exact Acc.intro _ (fun y hy => by
            rcases hy with ⟨cc, h1, h2⟩
            cases h1
            simp [m0O] at h2
            subst h2
            exact Acc.intro _ (fun _ h3 => by rcases h3 with ⟨cc', h4, -⟩; cases h4))⟩ }

/-- Главный результат формализации: набор аксиом совместен. -/
theorem kelp_consistent : Nonempty (KelpAx m0S m0O) :=
  ⟨m0_ok⟩

structure KelpAxNoA12a (S : KelpSorts) (O : KelpOps S)
    [LinearOrder S.Val] [OrderTop S.Val] [OrderBot S.Val] where
  a1 : ∀ r, O.ByTool r ≠ O.ByModel r
  a2  : (∀ r, O.ByTool r = true → O.layer r ∈ O.L_tool) ∧
        (∀ r, O.ByModel r = true → O.layer r ∈ O.L_model) ∧
        Disjoint O.L_tool O.L_model
  a3o : ∀ o, ∃! p, O.pin_obs o = p
  a3v : ∀ v, ∃! p, O.pin_view v = p
  a4  : ∀ v v', O.verLE v v' → O.recV v ⊆ O.recV v' ∧
        ∀ r ∈ O.recV v, O.contentV r v' = O.contentV r v
  a5  : ∀ r r', O.pin_obs (O.obs_r r) ≠ O.pin_obs (O.obs_r r') →
        O.sameReg r r' = true →
        ∃ c, O.asserts c (O.quoteSame r r') = true ∧ ∃ x, x ∈ O.basis c
  a6  : ∀ v, O.costSer (O.serView v) ≤ O.budget v
  a7  : ∀ v r, r ∈ O.RegPin (O.pin_view v) → ∃ a, O.covered a v = true ∧ r ∈ O.expand a
  a8  : ∀ T : Set S.Reg, ∃ a, O.expand a = T
  a9  : ∀ v r, r ∈ O.RegPin (O.pin_view v) → O.status r = Status.partial_ →
        ∃ r', r' ∈ O.RegPin (O.pin_view v) ∧ O.partOf r' r ∧
              O.status r' = Status.unreadable ∧ O.covered (O.addr r') v = true
  a10 : ∀ m a v, O.covered a v = true → m ∈ O.marksA a v →
        (∃ r r', r ∈ O.expand a ∧ r' ∈ O.expand a ∧ r ≠ r') →
        O.uniform m a = true ∨ O.enumerated m a v = true ∨
        ∃ am, O.covered am v = true ∧
              O.expand am = {r | r ∈ O.expand a ∧ O.mReg m r = true} ∧
              m ∈ O.marksA am v
  a11 : ∀ v, (∃ c, c ∈ O.answer v) → marksV S O v ⊆ marksCSet S O (O.answer v)
  a12b : ∀ c b, b ∈ O.basis c → O.capC c ≤ capRec S O b
  a12c : ∀ c, O.cfC c ≤ O.capC c
  a13 : ∀ c, O.st c = ClaimStatus.grounded →
        (∃ x, x ∈ O.basis c) ∧ (∃ a, a ∈ O.src c) ∧
        (∀ b ∈ O.basis c, ∃ o, b = inO o) ∧
        (∀ a ∈ O.src c, O.delivered a (O.viewC c) = true) ∧
        ¬∃ d, d ∈ DStar S O c ∧ O.blocks d = true
  a14 : ∀ o k, k ∈ O.Kobs o → O.resultK k o = CheckResult.fail →
        ∃ d, O.obs_d d = o ∧ O.scopeK k ⊆ O.scopeD d ∧ O.blocks d = true
  a15 : ∀ x y, O.sem x = O.sem y → O.canon x = O.canon y
  a16 : ∀ v r, r ∈ O.RegPin (O.pin_view v) → O.status r = Status.read →
        O.bytesA (O.addr r) v = O.bytesS (O.pin_view v) r
  /- опорное определение cap(o) как наибольшая нижняя грань -/
  capO_glb : ∀ o, (O.capO o ≤ ⊤) ∧
        (∀ h ∈ O.hyp o, O.capO o ≤ O.cfH h) ∧
        (∀ d, O.obs_d d = o → O.capO o ≤ O.capD d) ∧
        (∀ x, x ≤ ⊤ → (∀ h ∈ O.hyp o, x ≤ O.cfH h) →
              (∀ d, O.obs_d d = o → x ≤ O.capD d) → x ≤ O.capO o)
  capD_eq : ∀ d, O.capD d = O.setsCap (O.sev d)
  /- транзитивное замыкание basis: характеристика индукцией -/
  bs_incl : ∀ c, O.basis c ⊆ O.basisStar (inC c)
  bs_nonclm : ∀ r, (∀ c, r ≠ inC c) → O.basisStar r = ∅
  bs_ind : ∀ (P : Rec S → Prop) (c : S.Clm),
        (∀ b, b ∈ O.basis c → P b) →
        (∀ b, b ∈ O.basis c → ∀ z, z ∈ O.basisStar b → P z) →
        ∀ x, x ∈ O.basisStar (inC c) → P x
  wf : WellFounded (basisRel S O)

structure KelpAxNoA12b (S : KelpSorts) (O : KelpOps S)
    [LinearOrder S.Val] [OrderTop S.Val] [OrderBot S.Val] where
  a1 : ∀ r, O.ByTool r ≠ O.ByModel r
  a2  : (∀ r, O.ByTool r = true → O.layer r ∈ O.L_tool) ∧
        (∀ r, O.ByModel r = true → O.layer r ∈ O.L_model) ∧
        Disjoint O.L_tool O.L_model
  a3o : ∀ o, ∃! p, O.pin_obs o = p
  a3v : ∀ v, ∃! p, O.pin_view v = p
  a4  : ∀ v v', O.verLE v v' → O.recV v ⊆ O.recV v' ∧
        ∀ r ∈ O.recV v, O.contentV r v' = O.contentV r v
  a5  : ∀ r r', O.pin_obs (O.obs_r r) ≠ O.pin_obs (O.obs_r r') →
        O.sameReg r r' = true →
        ∃ c, O.asserts c (O.quoteSame r r') = true ∧ ∃ x, x ∈ O.basis c
  a6  : ∀ v, O.costSer (O.serView v) ≤ O.budget v
  a7  : ∀ v r, r ∈ O.RegPin (O.pin_view v) → ∃ a, O.covered a v = true ∧ r ∈ O.expand a
  a8  : ∀ T : Set S.Reg, ∃ a, O.expand a = T
  a9  : ∀ v r, r ∈ O.RegPin (O.pin_view v) → O.status r = Status.partial_ →
        ∃ r', r' ∈ O.RegPin (O.pin_view v) ∧ O.partOf r' r ∧
              O.status r' = Status.unreadable ∧ O.covered (O.addr r') v = true
  a10 : ∀ m a v, O.covered a v = true → m ∈ O.marksA a v →
        (∃ r r', r ∈ O.expand a ∧ r' ∈ O.expand a ∧ r ≠ r') →
        O.uniform m a = true ∨ O.enumerated m a v = true ∨
        ∃ am, O.covered am v = true ∧
              O.expand am = {r | r ∈ O.expand a ∧ O.mReg m r = true} ∧
              m ∈ O.marksA am v
  a11 : ∀ v, (∃ c, c ∈ O.answer v) → marksV S O v ⊆ marksCSet S O (O.answer v)
  a12a : ∀ c, O.basis c = ∅ → O.capC c = ⊥
  a12c : ∀ c, O.cfC c ≤ O.capC c
  a13 : ∀ c, O.st c = ClaimStatus.grounded →
        (∃ x, x ∈ O.basis c) ∧ (∃ a, a ∈ O.src c) ∧
        (∀ b ∈ O.basis c, ∃ o, b = inO o) ∧
        (∀ a ∈ O.src c, O.delivered a (O.viewC c) = true) ∧
        ¬∃ d, d ∈ DStar S O c ∧ O.blocks d = true
  a14 : ∀ o k, k ∈ O.Kobs o → O.resultK k o = CheckResult.fail →
        ∃ d, O.obs_d d = o ∧ O.scopeK k ⊆ O.scopeD d ∧ O.blocks d = true
  a15 : ∀ x y, O.sem x = O.sem y → O.canon x = O.canon y
  a16 : ∀ v r, r ∈ O.RegPin (O.pin_view v) → O.status r = Status.read →
        O.bytesA (O.addr r) v = O.bytesS (O.pin_view v) r
  /- опорное определение cap(o) как наибольшая нижняя грань -/
  capO_glb : ∀ o, (O.capO o ≤ ⊤) ∧
        (∀ h ∈ O.hyp o, O.capO o ≤ O.cfH h) ∧
        (∀ d, O.obs_d d = o → O.capO o ≤ O.capD d) ∧
        (∀ x, x ≤ ⊤ → (∀ h ∈ O.hyp o, x ≤ O.cfH h) →
              (∀ d, O.obs_d d = o → x ≤ O.capD d) → x ≤ O.capO o)
  capD_eq : ∀ d, O.capD d = O.setsCap (O.sev d)
  /- транзитивное замыкание basis: характеристика индукцией -/
  bs_incl : ∀ c, O.basis c ⊆ O.basisStar (inC c)
  bs_nonclm : ∀ r, (∀ c, r ≠ inC c) → O.basisStar r = ∅
  bs_ind : ∀ (P : Rec S → Prop) (c : S.Clm),
        (∀ b, b ∈ O.basis c → P b) →
        (∀ b, b ∈ O.basis c → ∀ z, z ∈ O.basisStar b → P z) →
        ∀ x, x ∈ O.basisStar (inC c) → P x
  wf : WellFounded (basisRel S O)


/-! ## 6. Независимость A12: CE2 — пустое основание не даёт ⊥ -/

abbrev ce2O : KelpOps m0S := { m0O with
  basis := fun _ => ∅
  basisStar := fun _ => ∅
  st := fun _ => ClaimStatus.ungrounded }

set_option linter.flexible false in
theorem ce2_independent :
    Nonempty (KelpAxNoA12a m0S ce2O) ∧
    (∃ c, ce2O.basis c = ∅ ∧ ce2O.capC c ≠ ⊥) := by
  refine ⟨?_, ?_⟩
  · refine ⟨?_⟩
    refine {
      a1 := by simpa [ce2O] using m0_ok.a1
      a2 := by simpa [ce2O] using m0_ok.a2
      a3o := by simpa [ce2O] using m0_ok.a3o
      a3v := by simpa [ce2O] using m0_ok.a3v
      a4 := by simpa [ce2O] using m0_ok.a4
      a5 := by simpa [ce2O] using m0_ok.a5
      a6 := by simpa [ce2O] using m0_ok.a6
      a7 := by simpa [ce2O] using m0_ok.a7
      a8 := by simpa [ce2O] using m0_ok.a8
      a9 := by simpa [ce2O] using m0_ok.a9
      a10 := by simpa [ce2O] using m0_ok.a10
      a11 := by simpa [ce2O] using m0_ok.a11
      a12b := by
        intro c b hb
        exfalso
        simpa [ce2O] using hb
      a12c := by simpa [ce2O] using m0_ok.a12c
      a13 := by
        intro c hg
        exfalso
        simpa [ce2O] using hg
      a14 := by simpa [ce2O] using m0_ok.a14
      a15 := by simpa [ce2O] using m0_ok.a15
      a16 := by simpa [ce2O] using m0_ok.a16
      capO_glb := by simpa [ce2O] using m0_ok.capO_glb
      capD_eq := by simpa [ce2O] using m0_ok.capD_eq
      bs_incl := by
        intro c b hb
        exfalso
        simpa [ce2O] using hb
      bs_nonclm := by
        intro r _
        simp [ce2O]
      bs_ind := by
        intro P c _ _ x hx
        exfalso
        simpa [ce2O] using hx
      wf := by
        refine ⟨fun x => Acc.intro x ?_⟩
        intro y hy
        exfalso
        simpa [ce2O, basisRel] using hy }
  · refine ⟨(), ?_, ?_⟩
    · simp [ce2O]
    · simp [ce2O]
      decide


/-! ## 7. Независимость A12b: CE1 — рост потолка по цепочке утверждений -/

abbrev ce1S : KelpSorts := { m0S with Clm := Bool }

abbrev ce1O : KelpOps ce1S := {
  ByTool := fun r => match r with
    | inl _ => true
    | inr (inl _) => true
    | inr (inr (inl d)) => nomatch d
    | inr (inr (inr _)) => false
  ByModel := fun r => match r with
    | inl _ => false
    | inr (inl _) => false
    | inr (inr (inl d)) => nomatch d
    | inr (inr (inr _)) => true
  layer := fun r => match r with
    | inl _ => MLayer.z
    | inr (inl _) => MLayer.z
    | inr (inr (inl d)) => nomatch d
    | inr (inr (inr _)) => MLayer.aM
  L_tool := {MLayer.z, MLayer.e}
  L_model := {MLayer.aM}
  pin_obs := fun _ => ()
  pin_view := fun _ => ()
  obs_r := fun _ => ()
  obs_d := fun d => nomatch d
  hyp := fun _ => Set.univ
  cfH := fun _ => (1000 : Fin 1001)
  cfC := fun _ => (500 : Fin 1001)
  capO := fun _ => (1000 : Fin 1001)
  capD := fun d => nomatch d
  capC := fun c => if c then (950 : Fin 1001) else (610 : Fin 1001)
  sev := fun d => nomatch d
  blocks := fun d => nomatch d
  setsCap := fun _ => (1000 : Fin 1001)
  scopeD := fun d => nomatch d
  scopeK := fun k => nomatch k
  basis := fun c => if c then ({inC false} : Set (Rec ce1S)) else ({inO ()} : Set (Rec ce1S))
  basisStar := fun r => match r with
    | inl _ => ∅
    | inr (inl _) => ∅
    | inr (inr (inl d)) => nomatch d
    | inr (inr (inr c)) =>
      if c then ({inC false, inO ()} : Set (Rec ce1S)) else ({inO ()} : Set (Rec ce1S))
  src := fun _ => {MAddr.a0}
  expand := fun a => match a with | MAddr.a0 => Set.univ | MAddr.aE => ∅
  addr := fun _ => MAddr.a0
  covered := fun a _ => match a with | MAddr.a0 => true | MAddr.aE => false
  delivered := fun a _ => match a with | MAddr.a0 => true | MAddr.aE => false
  marksC := fun _ => ∅
  marksA := fun _ _ => ∅
  mReg := fun m => nomatch m
  uniform := fun m => nomatch m
  enumerated := fun m => nomatch m
  status := fun _ => Status.read
  st := fun c => if c then ClaimStatus.derived else ClaimStatus.grounded
  recV := fun _ => Set.univ
  contentV := fun _ _ => ()
  verLE := fun _ _ => True
  budget := fun _ => 1000
  costSer := fun _ => 1
  serView := fun _ => ()
  Kobs := fun _ => ∅
  resultK := fun k => nomatch k
  sem := fun _ => ()
  canon := fun _ => ()
  bytesA := fun _ _ => ()
  bytesS := fun _ _ => ()
  sameReg := fun _ _ => true
  asserts := fun _ _ => false
  quoteSame := fun _ _ => ()
  answer := fun _ => ({false} : Set Bool)
  viewC := fun _ => ()
  RegPin := fun _ => Set.univ
  partOf := fun _ _ => False }

set_option linter.flexible false in
theorem ce1_independent :
    Nonempty (KelpAxNoA12b ce1S ce1O) ∧
    ¬ (∀ c b, b ∈ ce1O.basis c → ce1O.capC c ≤ capRec ce1S ce1O b) := by
  refine ⟨?_, ?_⟩
  · refine ⟨?_⟩
    refine {
      a1 := by
        intro r
        cases r with
        | inl _ => simp [ce1O]
        | inr h =>
          cases h with
          | inl _ => simp [ce1O]
          | inr h2 =>
            cases h2 with
            | inl d => cases d
            | inr _ => simp [ce1O]
      a2 := by
        refine ⟨?_, ?_, ?_⟩
        · intro r hr
          cases r with
          | inl _ => simp [ce1O]
          | inr h =>
            cases h with
            | inl _ => simp [ce1O]
            | inr h2 =>
              cases h2 with
              | inl d => cases d
              | inr _ => cases hr
        · intro r hr
          cases r with
          | inl _ => cases hr
          | inr h =>
            cases h with
            | inl _ => cases hr
            | inr h2 =>
              cases h2 with
              | inl d => cases d
              | inr _ => simp [ce1O]
        · rw [Set.disjoint_left]
          intro x hx1 hx2
          simp [ce1O] at hx1 hx2
          rcases hx1 with rfl | rfl <;> simp at hx2
      a3o := fun o => ⟨(), rfl, fun _ h => h.symm⟩
      a3v := fun v => ⟨(), rfl, fun _ h => h.symm⟩
      a4 := by intro v v' _; exact ⟨fun _ _ => Set.mem_univ _, fun _ _ => rfl⟩
      a5 := by intro r r' h; exfalso; exact h rfl
      a6 := by intro v; simp [ce1O]
      a7 := by intro v r _; exact ⟨MAddr.a0, rfl, Set.mem_univ _⟩
      a8 := by
        intro T
        by_cases h : (() : Unit) ∈ T
        · refine ⟨MAddr.a0, ?_⟩; ext x; simp [ce1O, h]
        · refine ⟨MAddr.aE, ?_⟩; ext x; simp [ce1O, h]
      a9 := by intro v r _ hs; cases hs
      a10 := by intro m a v _ hm; cases hm
      a11 := by intro v _; simp [marksV, marksCSet, AddrV, ce1O]
      a12a := by
        intro c hc
        cases c with
        | false =>
          exfalso
          have hmem : inO () ∈ ce1O.basis false := by simp [ce1O]
          rw [hc] at hmem
          simpa using hmem
        | true =>
          exfalso
          have hmem : inC false ∈ ce1O.basis true := by simp [ce1O]
          rw [hc] at hmem
          simpa using hmem
      a12c := by
        intro c
        cases c <;> decide
      a13 := by
        intro c hg
        cases c with
        | false =>
          refine ⟨⟨inO (), by simp [ce1O]⟩, ⟨MAddr.a0, by simp [ce1O]⟩, ?_, ?_, ?_⟩
          · intro b hb; simp [ce1O] at hb; subst hb; exact ⟨(), rfl⟩
          · intro a ha; simp [ce1O] at ha; subst ha; rfl
          · rintro ⟨d, -, -⟩; cases d
        | true => simp [ce1O] at hg
      a14 := by intro o k hk; cases hk
      a15 := by intro x y _; rfl
      a16 := by intro v r _ _; rfl
      capO_glb := by
        intro o
        refine And.intro le_rfl ?_
        refine And.intro (fun h _ => le_rfl) ?_
        refine And.intro (fun d _ => by cases d) ?_
        intro x hx _ _
        exact hx
      capD_eq := by intro d; cases d
      bs_incl := by
        intro c b hb
        cases c with
        | false => simpa [ce1O, inC] using hb
        | true =>
          simp [ce1O, inC] at hb ⊢
          exact Or.inl hb
      bs_nonclm := by
        intro r hnot
        cases r with
        | inl _ => rfl
        | inr tail =>
          cases tail with
          | inl _ => rfl
          | inr tail2 =>
            cases tail2 with
            | inl d => cases d
            | inr c => exact absurd rfl (hnot c)
      bs_ind := by
        intro P c hb hs x hx
        cases c with
        | false =>
          simp [ce1O, inC] at hx
          subst hx
          exact hb (inO ()) (by simp [ce1O])
        | true =>
          simp [ce1O, inC] at hx
          rcases hx with rfl | rfl
          · exact hb (inC false) (by simp [ce1O])
          · exact hs (inC false) (by simp [ce1O]) (inO ()) (by simp [ce1O, inC])
      wf := by
        have noPred : ∀ x : Rec ce1S, (∀ cc, x ≠ inC cc) → Acc (basisRel ce1S ce1O) x := by
          intro x hx
          refine Acc.intro x ?_
          intro y hy
          exfalso
          rcases hy with ⟨cc, hcc, _⟩
          exact hx cc hcc
        have accO : Acc (basisRel ce1S ce1O) (inO ()) :=
          noPred _ (by intro cc h; simp [inO, inC] at h)
        have accF : Acc (basisRel ce1S ce1O) (inC false) := by
          refine Acc.intro _ ?_
          intro y hy
          rcases hy with ⟨cc, hcc, hyb⟩
          have hcc' : cc = false := by
            simp only [inC] at hcc
            injection hcc with h1
            injection h1 with h2
            injection h2 with h3
            exact h3.symm
          subst cc
          simp [ce1O] at hyb
          rw [hyb]
          exact accO
        have accT : Acc (basisRel ce1S ce1O) (inC true) := by
          refine Acc.intro _ ?_
          intro y hy
          rcases hy with ⟨cc, hcc, hyb⟩
          have hcc' : cc = true := by
            simp only [inC] at hcc
            injection hcc with h1
            injection h1 with h2
            injection h2 with h3
            exact h3.symm
          subst cc
          simp [ce1O] at hyb
          rw [hyb]
          exact accF
        refine ⟨fun x => ?_⟩
        cases x with
        | inl val => cases val; exact accO
        | inr tail =>
          cases tail with
          | inl val =>
            cases val
            exact noPred _ (by intro cc h; simp [inH, inC] at h; cases h)
          | inr tail2 =>
            cases tail2 with
            | inl d => cases d
            | inr c =>
              cases c with
              | false => exact accF
              | true => exact accT
    }
  · intro h
    have h' := h true (inC false) (by simp [ce1O])
    have hc : capRec ce1S ce1O (inC false) = (610 : Fin 1001) := rfl
    rw [hc] at h'
    exact absurd h' (by decide)

