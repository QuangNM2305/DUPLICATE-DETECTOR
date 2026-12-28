import Mathlib

namespace Dedup
open Finset
open scoped symmDiff

variable {α : Type*} [DecidableEq α]

/-! ## Khoảng cách Jaccard (Lean quy ước 0 / 0 = 0) -/

def jdist (A B : Finset α) : ℚ := ((A ∆ B).card : ℚ) / ((A ∪ B).card : ℚ)

lemma symmDiff_sub_union (A B : Finset α) : A ∆ B ⊆ A ∪ B := by
  intro x hx
  simp only [Finset.mem_symmDiff, mem_union] at hx ⊢
  tauto

theorem jdist_nonneg (A B : Finset α) : 0 ≤ jdist A B := by
  unfold jdist; positivity

theorem jdist_le_one (A B : Finset α) : jdist A B ≤ 1 :=
  div_le_one_of_le₀ (by exact_mod_cast card_le_card (symmDiff_sub_union A B)) (by positivity)

theorem jdist_comm (A B : Finset α) : jdist A B = jdist B A := by
  unfold jdist; rw [symmDiff_comm, union_comm]

theorem jdist_eq_zero (A B : Finset α) : jdist A B = 0 ↔ A = B := by
  constructor
  · intro h
    rcases div_eq_zero_iff.mp h with h | h
    · have h' : A ∆ B = ∅ := card_eq_zero.mp (by exact_mod_cast h)
      exact symmDiff_eq_bot.mp h'
    · have h' : A ∪ B = ∅ := card_eq_zero.mp (by exact_mod_cast h)
      rw [union_eq_empty] at h'
      rw [h'.1, h'.2]
  · rintro rfl
    simp [jdist]

lemma count_key (A B C : Finset α) :
    (A ∆ C).card + (B \ (A ∪ C)).card ≤ (A ∆ B).card + (B ∆ C).card := by
  have hd : Disjoint (A ∆ C) (B \ (A ∪ C)) := by
    rw [Finset.disjoint_left]
    intro x h1 h2
    simp only [Finset.mem_symmDiff, mem_sdiff, mem_union] at h1 h2
    tauto
  have hs : A ∆ C ∪ B \ (A ∪ C) ⊆ A ∆ B ∪ B ∆ C := by
    intro x hx
    simp only [Finset.mem_symmDiff, mem_sdiff, mem_union] at hx ⊢
    tauto
  rw [← card_union_of_disjoint hd]
  exact (card_le_card hs).trans (card_union_le _ _)

lemma over_le (X Y U : Finset α) (h : X ∪ Y ⊆ U) :
    ((X ∆ Y).card : ℚ) / (U.card : ℚ) ≤ jdist X Y := by
  rcases (X ∪ Y).eq_empty_or_nonempty with h0 | h0
  · rw [union_eq_empty] at h0
    simp [jdist, h0.1, h0.2]
  · unfold jdist
    apply div_le_div_of_nonneg_left (by positivity)
    · exact_mod_cast h0.card_pos
    · exact_mod_cast card_le_card h

theorem jdist_triangle (A B C : Finset α) : jdist A C ≤ jdist A B + jdist B C := by
  rcases (A ∪ C).eq_empty_or_nonempty with h0 | h0
  · rw [union_eq_empty] at h0
    have hac : A = C := by rw [h0.1, h0.2]
    rw [(jdist_eq_zero A C).mpr hac]
    exact add_nonneg (jdist_nonneg _ _) (jdist_nonneg _ _)
  have hT : (A ∪ C).card + (B \ (A ∪ C)).card = (A ∪ B ∪ C).card := by
    rw [add_comm, card_sdiff_add_card]
    congr 1
    ext x
    simp only [mem_union]
    tauto
  have hy : (0 : ℚ) < ((A ∪ C).card : ℚ) := by exact_mod_cast h0.card_pos
  have hxy : ((A ∆ C).card : ℚ) ≤ ((A ∪ C).card : ℚ) := by
    exact_mod_cast card_le_card (symmDiff_sub_union A C)
  have hsum : ((A ∪ C).card : ℚ) + ((B \ (A ∪ C)).card : ℚ) = ((A ∪ B ∪ C).card : ℚ) := by
    exact_mod_cast hT
  have hk : ((A ∆ C).card : ℚ) + ((B \ (A ∪ C)).card : ℚ)
      ≤ ((A ∆ B).card : ℚ) + ((B ∆ C).card : ℚ) := by
    exact_mod_cast count_key A B C
  have hs0 : (0 : ℚ) ≤ ((B \ (A ∪ C)).card : ℚ) := by positivity
  have hBC : B ∪ C ⊆ A ∪ B ∪ C := by
    intro x hx
    simp only [mem_union] at hx ⊢
    tauto
  calc jdist A C
      ≤ (((A ∆ C).card : ℚ) + ((B \ (A ∪ C)).card : ℚ)) / ((A ∪ B ∪ C).card : ℚ) := by
        rw [← hsum]
        unfold jdist
        rw [div_le_div_iff₀ hy (by linarith)]
        nlinarith [mul_le_mul_of_nonneg_right hxy hs0]
    _ ≤ (((A ∆ B).card : ℚ) + ((B ∆ C).card : ℚ)) / ((A ∪ B ∪ C).card : ℚ) := by gcongr
    _ = ((A ∆ B).card : ℚ) / ((A ∪ B ∪ C).card : ℚ)
          + ((B ∆ C).card : ℚ) / ((A ∪ B ∪ C).card : ℚ) := add_div _ _ _
    _ ≤ jdist A B + jdist B C :=
        add_le_add (over_le A B _ subset_union_left) (over_le B C _ hBC)

/-! ## Gần trùng không bắc cầu -/

theorem near_not_transitive :
    jdist ({1, 2} : Finset ℕ) {1, 2, 3} ≤ 1/3 ∧
    jdist ({1, 2, 3} : Finset ℕ) {2, 3} ≤ 1/3 ∧
    ¬ jdist ({1, 2} : Finset ℕ) {2, 3} ≤ 1/3 := by
  have a : (({1, 2} : Finset ℕ) ∆ {1, 2, 3}).card = 1 := by decide
  have b : (({1, 2} : Finset ℕ) ∪ {1, 2, 3}).card = 3 := by decide
  have c : (({1, 2, 3} : Finset ℕ) ∆ {2, 3}).card = 1 := by decide
  have d : (({1, 2, 3} : Finset ℕ) ∪ {2, 3}).card = 3 := by decide
  have e : (({1, 2} : Finset ℕ) ∆ {2, 3}).card = 2 := by decide
  have f : (({1, 2} : Finset ℕ) ∪ {2, 3}).card = 3 := by decide
  unfold jdist
  rw [a, b, c, d, e, f]
  norm_num

/-! ## Phân cụm: bao đóng tương đương -/

def cluster {δ : Type*} (R : δ → δ → Prop) : Setoid δ :=
  ⟨Relation.EqvGen R,
    ⟨Relation.EqvGen.refl,
     fun h => Relation.EqvGen.symm _ _ h,
     fun h₁ h₂ => Relation.EqvGen.trans _ _ _ h₁ h₂⟩⟩

/-- Mọi quan hệ tương đương chứa R đều chứa `cluster R`. -/
theorem cluster_least {δ : Type*} (R : δ → δ → Prop) (s : Setoid δ)
    (hs : ∀ x y, R x y → s.r x y) {x y : δ} (h : Relation.EqvGen R x y) : s.r x y := by
  induction h with
  | rel x y h => exact hs x y h
  | refl x => exact s.iseqv.refl x
  | symm x y _ ih => exact s.iseqv.symm ih
  | trans x y z _ _ ih₁ ih₂ => exact s.iseqv.trans ih₁ ih₂

/-! ## Hợp nhất (mức tập khoá) -/

def mergeAll (l : List (Finset α)) : Finset α := l.foldr (· ∪ ·) ∅

theorem merge_semilattice (A B C : Finset α) :
    A ∪ B = B ∪ A ∧ (A ∪ B) ∪ C = A ∪ (B ∪ C) ∧ A ∪ A = A :=
  ⟨union_comm A B, union_assoc A B C, union_self A⟩

theorem mergeAll_perm {l₁ l₂ : List (Finset α)} (h : l₁.Perm l₂) :
    mergeAll l₁ = mergeAll l₂ := by
  unfold mergeAll
  induction h with
  | nil => rfl
  | cons x _ ih => simp only [List.foldr_cons, ih]
  | swap x y l =>
      simp only [List.foldr_cons]
      exact union_left_comm _ _ _
  | trans _ _ ih₁ ih₂ => exact ih₁.trans ih₂

end Dedup
