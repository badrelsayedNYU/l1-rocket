' Places every part from out\place.csv (part, x, y, z mm, rows = part X, Y, Z axes in assembly coordinates), fixes them, checks
' interference, writes mass properties and saves views.
Sub Shot(a As Object, ByVal v As String, ByVal id As Integer, ByVal nm As String, ByVal roll As Double)
a.ClearSelection2 True
a.ShowNamedView2 v, id
If roll <> 0 Then a.ActiveView.RollBy roll
a.ViewZoomtofit2
a.GraphicsRedraw2
a.SaveBMP W & "\out\" & nm & ".bmp", 2400, 1350
End Sub
Sub Build(ByVal csvn As String, ByVal asmn As String, ByVal full As Boolean)
On Error GoTo fail
Set sw = Application.SldWorks
Dim a As Object, ln As String, p() As String, n As Integer, e As Long, wn As Long, i As Integer, q As Integer, k As Integer
Dim nm() As String, tr() As Double, cs() As String, pd As Object
ReDim nm(60): ReDim tr(60 * 16)
Open W & "\out\" & csvn For Input As #7
Do While Not EOF(7)
  Line Input #7, ln
  If Len(Trim(ln)) > 0 Then
    p = Split(ln, ","): nm(n) = p(0)
    For q = 0 To 8: tr(16 * n + q) = Val(p(4 + q)): Next q
    For q = 0 To 2: tr(16 * n + 9 + q) = Val(p(1 + q)) / 1000: Next q
    tr(16 * n + 12) = 1
    Set pd = sw.OpenDoc6(p(0), 1, 1, "", e, wn): pd.Visible = False
    n = n + 1
  End If
Loop
Close #7
ReDim Preserve nm(n - 1): ReDim Preserve tr(16 * n - 1): ReDim cs(n - 1)
Set a = sw.NewDocument(sw.GetUserPreferenceStringValue(9), 0, 0, 0)
If a Is Nothing Then Set a = sw.NewDocument("C:\ProgramData\SOLIDWORKS\SOLIDWORKS 2027\templates\Assembly.ASMDOT", 0, 0, 0)
Dim comps As Variant, cc As Object, mu As Object, t(15) As Double
comps = a.AddComponents3((nm), (tr), (cs))
Set mu = sw.GetMathUtility
For i = 0 To UBound(comps)
  Set cc = comps(i)
  For q = 0 To 15: t(q) = tr(16 * i + q): Next q
  cc.Transform2 = mu.CreateTransform((t))
  cc.Select4 False, Nothing, False
  a.FixComponent
Next i
a.ForceRebuild3 False
a.Extension.SaveAs3 W & "\" & asmn & ".SLDASM", 0, 1, Nothing, Nothing, e, wn
LG "assembly " & (UBound(comps) + 1) & " components, save err=" & e
If Not full Then
  Shot a, "*Front", 1, "view_exploded", 1.5707963
  GoTo fin
End If
Dim mp As Object, c As Variant
Set mp = a.Extension.CreateMassProperty: c = mp.CenterOfMass
LG "assembly mass g " & Format(mp.Mass * 1000, "0.00") & " CG mm " & Format(c(0) * 1000, "0.000") & " " & Format(c(1) * 1000, "0.000") & " " & Format(c(2) * 1000, "0.000")
Dim im As Object, r As Variant, ic As Variant
Set im = a.InterferenceDetectionManager
im.TreatCoincidenceAsInterference = False: im.IncludeMultibodyPartInterferences = False
r = im.GetInterferences
If IsEmpty(r) Then
  LG "interferences: 0"
Else
  For k = 0 To UBound(r)
    ic = r(k).Components: LG "INTERFERENCE " & ic(0).Name2 & " / " & ic(1).Name2 & " mm3 " & Format(r(k).Volume * 1000000000#, "0.00")
  Next k
End If
im.Done
Shot a, "*Front", 1, "view_front", 1.5707963
Shot a, "*Isometric", 7, "view_iso", 1.05
Shot a, "*Back", 2, "view_rail", 1.5707963
Shot a, "*Bottom", 6, "view_aft", 0
a.Save3 1, e, wn
Dim sd As Object
Set sd = a.ModelViewManager.CreateSectionViewData
Set sd.FirstPlane = a.FeatureByName("Front Plane")
sd.ShowSectionCap = True
LG "section " & a.ModelViewManager.CreateSectionView(sd)
Shot a, "*Front", 1, "view_section", 1.5707963
GoTo fin
fin:
If Not full Then a.Save3 1, e, wn
LG asmn & " done"
Exit Sub
fail:
LG "ERROR " & Err.Number & " " & Err.Description
End Sub

Sub main()
@CALL@
End Sub
